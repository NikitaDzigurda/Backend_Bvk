import asyncio
import json

import aiohttp
import logging
import uuid
from dataclasses import dataclass

import websockets
from aiohttp import FormData
from starlette import status
from starlette.background import BackgroundTasks
from starlette.datastructures import UploadFile
from starlette.websockets import WebSocket
from websockets import State, connect

from model import RecognitionTaskModel
from model.recognition_task_model import RecognitionTaskStatus
from repository import UploadsRepository, RecognitionTasksRepository
from repository.recognition_tasks_repository import RecognitionTaskNotFoundException
from service import AuthService
from settings import DBSettings


class AccessDeniedException(Exception):
    pass

class AlreadyConnectedException(Exception):
    pass

class TaskAlreadyCompleteException(Exception):
    pass

active_connections = {}

@dataclass
class RecognitionService:
    auth_service: AuthService
    uploads_repository: UploadsRepository
    recognition_tasks_repository: RecognitionTasksRepository

    async def start_task(self, file: UploadFile, user_id, background_tasks: BackgroundTasks):
        upload = await self.receive_file(file, user_id)
        new_task = await self.recognition_tasks_repository.add_task(upload_id=upload.id, user_id=user_id)
        await self.__start_ml_task(new_task, background_tasks)

        return new_task

    async def receive_file(self, file: UploadFile, user_id):
        upload = await self.uploads_repository.create_upload(file, user_id)
        return upload

    async def get_task(self, id: uuid.UUID):
        return await self.recognition_tasks_repository.get_task(id)

    async def get_task_image(self, id: uuid.UUID, user_id):
        task = await self.recognition_tasks_repository.get_task(id)
        if task.user_id != user_id:
            raise AccessDeniedException

        return task.upload.filename

    async def connect_status_websocket(self, websocket: WebSocket, task_id: uuid.UUID):
        if task_id in active_connections:
            await active_connections[task_id].disconnect()

        active_connections[task_id] = TaskStatusConnection(recognition_service=self, socket=websocket, task_id=task_id)
        return active_connections[task_id]

    async def disconnect_status_websocket(self, task_id):
        del active_connections[task_id]

    async def update_task_status(self, task: RecognitionTaskModel, new_status: RecognitionTaskStatus, result: str | None=None):
        await self.recognition_tasks_repository.update_task_status(task.id, new_status, result)
        if task.id not in active_connections:
            return

        await active_connections[task.id].send_status_update(new_status, result)

    async def __start_ml_task(self, task: RecognitionTaskModel, background_tasks: BackgroundTasks):
        # .add_task(test_ml_task, task, self)
        await recognition_task_queue.put(BackgroundRecognitionTask(task, self))

recognition_task_queue = asyncio.Queue()

@dataclass
class BackgroundRecognitionTask:
    task: RecognitionTaskModel
    service: RecognitionService

class TaskStatusConnection:
    recognition_service: RecognitionService
    socket: WebSocket
    user_id: int | None
    task_id: uuid.UUID
    task: RecognitionTaskModel | None
    is_authorized: bool

    def __init__(self, recognition_service, socket, task_id):
        self.recognition_service = recognition_service
        self.socket = socket
        self.task_id = task_id
        self.is_authorized = False

    async def connect(self):
        pass

    async def send_status_update(self, new_status: RecognitionTaskStatus, result: str | None, do_disconnect=True):
        if not self.is_authorized:
            return

        await self.socket.send_json({"status": new_status.name, "result": result})
        if new_status in (RecognitionTaskStatus.FAILED, RecognitionTaskStatus.COMPLETE):
            await self.disconnect()

    async def on_message(self, message):
        if self.is_authorized:
            return False

        if "access_token" not in message:
            await self.disconnect(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid authentication packet")
            return True

        try:
            self.task = await self.recognition_service.get_task(self.task_id)
        except RecognitionTaskNotFoundException:
            await self.disconnect(code=status.WS_1008_POLICY_VIOLATION, reason="Task not found")
            return True

        token = message["access_token"]
        user = await self.recognition_service.auth_service.authorize(token)
        if self.task.user_id != user.id:
            await self.disconnect(code=status.WS_1008_POLICY_VIOLATION, reason="Task not found")
            return True

        if self.task.status in (RecognitionTaskStatus.COMPLETE, RecognitionTaskStatus.FAILED):
            await self.disconnect(code=status.WS_1008_POLICY_VIOLATION, reason="Task had already been completed")
            return True

        self.user_id = user.id
        self.is_authorized = True
        await self.send_status_update(self.task.status, self.task.result)
        return False

    async def disconnect(self, code=status.WS_1000_NORMAL_CLOSURE, reason=""):
        if self.socket.state != State.CLOSED:
            await self.socket.close(code=code, reason=reason)

        await self.on_disconnect()

    async def on_disconnect(self):
        await self.recognition_service.disconnect_status_websocket(self.task_id)

async def background_ml_worker():
    logging.info("background_ml_worker started")
    while True:
        queue_item: BackgroundRecognitionTask = await recognition_task_queue.get()
        service = queue_item.service
        task_id = queue_item.task.id
        task = await service.get_task(task_id)

        await service.update_task_status(task, RecognitionTaskStatus.PROCESSING)
        logging.info(f"handling task {task.id}")

        try:
            is_successful = await handle_ml_task(task, service)
            if is_successful:
                logging.info("Task has been completed successfully")
            else:
                logging.info("Task hasn't been completed")
        except Exception as e:
            await service.update_task_status(task, RecognitionTaskStatus.FAILED, "Unexpected error occurred")
            raise e

async def handle_ml_task(task: RecognitionTaskModel, service: RecognitionService):
    data = FormData()
    data.add_field("username", DBSettings().ML_SERVICE_LOGIN)
    data.add_field("password", DBSettings().ML_SERVICE_PASSWORD)
    async with aiohttp.request("post", DBSettings().ML_SERVICE_URL + "/token", data=data) as request:
        token = (await request.json())["access_token"]

    logging.info(f"got token: {token}")

    file = open("user-uploads/" + task.upload.filename, 'rb')
    data = FormData()
    data.add_field("file", file, content_type="image/jpeg")
    async with aiohttp.request("post", DBSettings().ML_SERVICE_URL + "/upload", data=data, headers={"Authorization": f"Bearer {token}"}) as request:
        if request.status // 100 != 2:
            await service.update_task_status(task, RecognitionTaskStatus.FAILED, "Couldn't upload input")
            logging.info(f"status: {request.status} data: {await request.text()}")
            return False

        upload_id = (await request.json())["task_id"]
        logging.info(f"Upload_id {upload_id}")

    try:
        async with connect(DBSettings().ML_SERVICE_URL_WSS + f"/ws/{upload_id}?token={token}") as websocket:
            while True:
                message_text = await websocket.recv()
                logging.info(f"got message: {message_text}")
                message = json.loads(message_text)
                await service.update_task_status(task, RecognitionTaskStatus.PROCESSING, message["status"])
                if message["status"] == "Completed":
                    await service.update_task_status(task, RecognitionTaskStatus.COMPLETE, str(message["class"][0]))
                    return True

    except websockets.exceptions.ConnectionClosed:
        await service.update_task_status(task, RecognitionTaskStatus.FAILED, "Service unexpectedly disconnected")
        return False

async def test_ml_task(task: RecognitionTaskModel, recognition_service: RecognitionService):
    print("start task")
    try:
        await asyncio.sleep(20)
        print("processing task: " + str(task.id))
        await recognition_service.update_task_status(task, RecognitionTaskStatus.PROCESSING)
        await asyncio.sleep(20)
        print("task complete: " + str(task.id))
        await recognition_service.update_task_status(task, RecognitionTaskStatus.COMPLETE, "Complete in 2 seconds")
    except Exception as e:
        await recognition_service.update_task_status(task, RecognitionTaskStatus.FAILED, "Unexpected error occurred")
        raise e
