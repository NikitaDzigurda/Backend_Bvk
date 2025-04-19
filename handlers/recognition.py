import json
import uuid
from json import JSONDecodeError
from typing import Annotated

from fastapi import APIRouter, UploadFile, HTTPException, WebSocketException
from fastapi.exceptions import WebSocketRequestValidationError
from fastapi.params import Depends
from jose import jwt
from starlette import status
from starlette.background import BackgroundTasks
from starlette.responses import FileResponse
from starlette.websockets import WebSocket, WebSocketDisconnect

from dependencies import RecognitionServiceDep, CurrentUserDep
from model import UserModel
from model.recognition_task_model import AnalysisModel, AnalysisMode
from repository.recognition_tasks_repository import RecognitionTaskNotFoundException
from repository.uploads_repository import UploadNotFoundException, UploadsFileDoesntExist
from schema.recongition_task import TaskStartOptions
from service.recognition_service import AccessDeniedException, AlreadyConnectedException, TaskAlreadyCompleteException, \
    TaskStatusConnection
from settings import DBSettings

router = APIRouter(
    prefix='/recognition',
    tags=['recognition']
)

SUPPORTED_FILETYPES = ["application/vnd.openxmlformats-officedocument.presentationml.presentation", "application/vnd.ms-powerpoint", "application/pdf"]

@router.post("/task", description="Upload file for further processing. Supports .pptx, .ppt, .pdf files", responses={
    "413": {
        "description": "Given file exceeds upload limit"
    },
    "415": {
        "description": "Given file has wrong type"
    }
})
async def upload_file(recognition_service: RecognitionServiceDep, file: UploadFile, current_user: CurrentUserDep):
    if file.size > 20 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File exceeds 20MB limit")

    if file.content_type not in SUPPORTED_FILETYPES:
        print(file.content_type + " type")
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Wrong file type")

    task = await recognition_service.upload_task(file, current_user)

    return {"task_id": task.id}

@router.post("/task/{id}/start", description="Puts the task with the given id to the queue.", responses={
    "404": {
        "description": "Task with the given id doesn't exist or a current user doesn't have access to it"
    }
})
async def start_task(id: uuid.UUID, recognition_service: RecognitionServiceDep, current_user: CurrentUserDep, background_tasks: BackgroundTasks, options: TaskStartOptions):
    try:
        await recognition_service.start_task(id, current_user, background_tasks, options)
    except RecognitionTaskNotFoundException:
        raise HTTPException(status_code=404, detail="Task not found")
    except AccessDeniedException:
        raise HTTPException(status_code=404, detail="Task not found")

@router.websocket("/task/{id}/status")
async def task_live_status(websocket: WebSocket, id: uuid.UUID,
                           recognition_service: RecognitionServiceDep):
    await websocket.accept()

    connection: TaskStatusConnection = await recognition_service.connect_status_websocket(websocket, id)

    try:
        while True:
            message = None
            try:
                message = await websocket.receive_json()
            except JSONDecodeError:
                await connection.disconnect(code=status.WS_1008_POLICY_VIOLATION, reason="JSON decode error")

            do_disconnect = await connection.on_message(message)
            if do_disconnect:
                break

    except WebSocketDisconnect:
        await connection.on_disconnect()
