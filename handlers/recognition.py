import uuid

from fastapi import APIRouter, UploadFile, HTTPException, WebSocketException
from fastapi.exceptions import WebSocketRequestValidationError
from jose import jwt
from starlette import status
from starlette.background import BackgroundTasks
from starlette.responses import FileResponse
from starlette.websockets import WebSocket, WebSocketDisconnect

from dependencies import RecognitionServiceDep, CurrentUserDep
from repository.recognition_tasks_repository import RecognitionTaskNotFoundException
from repository.uploads_repository import UploadNotFoundException, UploadsFileDoesntExist
from service.recognition_service import AccessDeniedException, AlreadyConnectedException, TaskAlreadyCompleteException
from settings import DBSettings

router = APIRouter(
    prefix='/recognition',
    tags=['recognition']
)

@router.post("/task")
async def upload_image(recognition_service: RecognitionServiceDep, file: UploadFile, current_user: CurrentUserDep, background_tasks: BackgroundTasks):
    if file.size > 5 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File exceeds 5MB limit")

    if file.content_type not in "image/png":
        print(file.content_type + " type")
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Wrong file type")

    task = await recognition_service.start_task(file, current_user, background_tasks)

    return {"task_id": task.id}

@router.get("/task/{id}/image")
async def get_task_image(id: uuid.UUID, recognition_service: RecognitionServiceDep, current_user: CurrentUserDep):
    try:
        filename = await recognition_service.get_task_image(id, current_user)
    except UploadNotFoundException:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Upload not found")
    except UploadsFileDoesntExist:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Upload's file not found")
    except AccessDeniedException:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Upload not found")

    return FileResponse(recognition_service.uploads_repository.get_file_path(filename), media_type="image/png")

@router.websocket("/task/{id}/status")
async def task_live_status(websocket: WebSocket, id: uuid.UUID, recognition_service: RecognitionServiceDep):
    request_header_dict = dict(websocket.headers)

    if 'access_token' not in request_header_dict.keys():
        return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    access_token = request_header_dict['access_token']
    payload = jwt.decode(access_token, DBSettings().JWT_SECRET_KEY, algorithms=[DBSettings().JWT_ENCODE_ALGORITHM])
    user_id: int = payload.get("user_id")

    await websocket.accept()

    try:
        connection = await recognition_service.connect_status_websocket(websocket, id, user_id)
    except AccessDeniedException:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Task not found")
    except RecognitionTaskNotFoundException:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Task not found")
    except AlreadyConnectedException:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Already connected")
    except TaskAlreadyCompleteException:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Task has already been completed")

    try:
        while True:
            await websocket.receive()
    except WebSocketDisconnect:
        await connection.on_disconnect()
