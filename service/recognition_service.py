import asyncio
import json

import logging
import os
import uuid
from dataclasses import dataclass

from starlette import status
from starlette.background import BackgroundTasks
from starlette.datastructures import UploadFile
from starlette.websockets import WebSocket
from websockets import State

from model import RecognitionTaskModel
from model.recognition_task_model import RecognitionTaskStatus, AnalysisMode
from repository import UploadsRepository, RecognitionTasksRepository
from repository.recognition_tasks_repository import RecognitionTaskNotFoundException
from schema.recongition_task import TaskStartOptions
from service import AuthService
from service.ai_service import process_images, process_text
from utils.pdf_utils import pptx_to_pdf, decompose_pdf_to_images, extract_text_from_pdf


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

    async def upload_task(self, file: UploadFile, user_id):
        upload = await self.receive_file(file, user_id)
        new_task = await self.recognition_tasks_repository.add_task(upload_id=upload.id, user_id=user_id)

        return new_task

    async def start_task(self, task_id, user_id, background_tasks: BackgroundTasks, options: TaskStartOptions):
        task = await self.recognition_tasks_repository.get_task(task_id)
        if task.user_id != user_id:
            raise AccessDeniedException

        await self.recognition_tasks_repository.update_task_options(task.id, options)
        await self.__start_ml_task(task, background_tasks)

    async def receive_file(self, file: UploadFile, user_id):
        upload = await self.uploads_repository.create_upload(file, user_id)
        return upload

    async def get_task(self, id: uuid.UUID):
        return await self.recognition_tasks_repository.get_task(id)

    async def get_task_file(self, id: uuid.UUID, user_id):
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
        if task_id in active_connections:
            del active_connections[task_id]

    async def update_task_status(self, task: RecognitionTaskModel, new_status: RecognitionTaskStatus, result: str | None=None, json_result=None):
        message = json_result if json_result is not None else {"message": result}
        await self.recognition_tasks_repository.update_task_status(task.id, new_status, json.dumps(message))
        if task.id not in active_connections:
            return

        await active_connections[task.id].send_status_update(new_status, message)

    async def __start_ml_task(self, task: RecognitionTaskModel, background_tasks: BackgroundTasks):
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

    async def send_status_update(self, new_status: RecognitionTaskStatus, result, do_disconnect=True):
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
        await self.send_status_update(self.task.status, json.loads(self.task.result) if self.task.result is not None else "")
        return False

    async def disconnect(self, code=status.WS_1000_NORMAL_CLOSURE, reason=""):
        if self.socket.state != State.CLOSED:
            await self.socket.close(code=code, reason=reason)

    async def on_disconnect(self):
        await self.recognition_service.disconnect_status_websocket(self.task_id)

async def background_ml_worker():
    logging.info("background_ml_worker started")
    while True:
        logging.info("Awaiting tasks...")
        queue_item: BackgroundRecognitionTask = await recognition_task_queue.get()
        service = queue_item.service
        task_id = queue_item.task.id
        task = await service.get_task(task_id)

        await service.update_task_status(task, RecognitionTaskStatus.PROCESSING)
        logging.info(f"handling task {task.id}")

        try:
            is_successful = await handle_task(task, service)
            if is_successful:
                logging.info("Task has been completed successfully")
            else:
                logging.warn("Task failed")
        except Exception as e:
            await service.update_task_status(task, RecognitionTaskStatus.FAILED, "Unexpected error occurred")
            raise e

async def handle_task(task: RecognitionTaskModel, service: RecognitionService):
    logging.info(f"handling task {task.id}")
    temp_dir = f"temp/" + str(task.id)
    os.mkdir(temp_dir)

    presentation_path = await service.uploads_repository.get_upload_file_path(task.upload)
    if task.upload.content_type in ("application/vnd.openxmlformats-officedocument.presentationml.presentation", "application/vnd.ms-powerpoint"):
        await service.update_task_status(task, RecognitionTaskStatus.PROCESSING, "Converting")
        pdf_path = temp_dir + "/" + str(task.upload_id) + ".pdf"
        await pptx_to_pdf(presentation_path, temp_dir)
        logging.info(f"converted presentation to pdf")
    else:
        pdf_path = presentation_path

    if task.analysis_mode == AnalysisMode.IMAGES:
        os.mkdir(temp_dir + "/images")
        slide_images = await decompose_pdf_to_images(f"{temp_dir}/{task.upload.id}.pdf", temp_dir + "/images")

        async def on_slide_processed(response, progress, max_progress):
            await service.update_task_status(task, RecognitionTaskStatus.PROCESSING, f"Analyzing {progress}/{max_progress}")

        results = await process_images(temp_dir + "/images", slide_images, on_slide_processed, custom_prompt=task.prompt, model=task.model)
    else:
        slide_texts = await extract_text_from_pdf(pdf_path)
        await service.update_task_status(task, RecognitionTaskStatus.PROCESSING, "Analyzing")
        results = await process_text(slide_texts, custom_prompt=task.prompt, model=task.model)

    await service.update_task_status(task, RecognitionTaskStatus.COMPLETE, json_result={"message": "done", "responses": results})
    return True
