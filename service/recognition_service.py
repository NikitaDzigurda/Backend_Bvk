import asyncio
import uuid
from dataclasses import dataclass
from http.client import HTTPException

from starlette.background import BackgroundTask, BackgroundTasks
from starlette.datastructures import UploadFile
from starlette.requests import HTTPConnection
from starlette.websockets import WebSocket
from websockets import State

from model import RecognitionTaskModel
from model.recognition_task_model import RecognitionTaskStatus
from repository import UploadsRepository, RecognitionTasksRepository


class AccessDeniedException(Exception):
    pass

class AlreadyConnectedException(Exception):
    pass

class TaskAlreadyCompleteException(Exception):
    pass

active_connections = {}

@dataclass
class RecognitionService:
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

    async def get_task_image(self, id: uuid.UUID, user_id):
        task = await self.recognition_tasks_repository.get_task(id)
        if task.user_id != user_id:
            raise AccessDeniedException

        return task.upload.filename

    async def connect_status_websocket(self, websocket: WebSocket, task_id: uuid.UUID, user_id):
        task = await self.recognition_tasks_repository.get_task(task_id)
        if task.user_id != user_id:
            raise AccessDeniedException

        if user_id in active_connections:
            await active_connections[user_id].disconnect()

        if task.status not in (RecognitionTaskStatus.PENDING, RecognitionTaskStatus.PROCESSING):
            raise TaskAlreadyCompleteException

        active_connections[user_id] = TaskStatusConnection(recognition_service=self, socket=websocket, user_id=user_id, task=task)
        return active_connections[user_id]

    async def disconnect_status_websocket(self, user_id):
        del active_connections[user_id]

    async def update_task_status(self, task: RecognitionTaskModel, new_status: RecognitionTaskStatus, result: str | None):
        await self.recognition_tasks_repository.update_task_status(task.id, new_status, result)
        if task.user_id not in active_connections:
            return

        await active_connections[task.user_id].send_status_update(new_status, result)

    async def __start_ml_task(self, task: RecognitionTaskModel, background_tasks: BackgroundTasks):
        background_tasks.add_task(test_ml_task, task, self)

@dataclass
class TaskStatusConnection:
    recognition_service: RecognitionService
    socket: WebSocket
    user_id: int
    task: RecognitionTaskModel

    async def connect(self):
        pass

    async def send_status_update(self, new_status: RecognitionTaskStatus, result: str | None, do_disconnect=True):
        await self.socket.send_json({"status": new_status.name, "result": result})
        if new_status in (RecognitionTaskStatus.FAILED, RecognitionTaskStatus.COMPLETE):
            await self.disconnect()

    async def disconnect(self):
        if self.socket.state != State.CLOSED:
            await self.socket.close()

    async def on_disconnect(self):
        await self.recognition_service.disconnect_status_websocket(self.user_id)

async def test_ml_task(task: RecognitionTaskModel, recognition_service: RecognitionService):
    print("start task")
    try:
        await asyncio.sleep(20)
        print("processing task: " + str(task.id))
        await recognition_service.update_task_status(task, RecognitionTaskStatus.PROCESSING, "")
        await asyncio.sleep(20)
        print("task complete: " + str(task.id))
        await recognition_service.update_task_status(task, RecognitionTaskStatus.COMPLETE, "Complete in 2 seconds")
    except Exception as e:
        await recognition_service.update_task_status(task, RecognitionTaskStatus.FAILED, "Unexpected error occurred")
        raise e
