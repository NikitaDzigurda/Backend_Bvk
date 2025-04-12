from fastapi import Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError

from typing import Annotated
from settings import DBSettings
from database.provider import get_db_session
from repository import UserRepository, UploadsRepository, RecognitionTasksRepository
from service import AuthService, UserService, RecognitionService
from exception import TokenNotCorrectException
from client import GoogleClient

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")

def get_uploads_repository(session: Annotated[AsyncSession, Depends(get_db_session)]) -> UploadsRepository:
    return UploadsRepository(session=session)

def get_recognition_tasks_repository(session: Annotated[AsyncSession, Depends(get_db_session)]):
    return RecognitionTasksRepository(session)

def get_recognition_service(uploads_repository: Annotated[UploadsRepository, Depends(get_uploads_repository)],
                            recognition_tasks_repository: Annotated[RecognitionTasksRepository, Depends(get_recognition_tasks_repository)]) -> RecognitionService:
    return RecognitionService(uploads_repository=uploads_repository, recognition_tasks_repository=recognition_tasks_repository)

RecognitionServiceDep = Annotated[RecognitionService, Depends(get_recognition_service)]

async def get_user_repository(session: Annotated[AsyncSession, Depends(get_db_session)]) -> UserRepository:
    return UserRepository(db_session=session)

async def google_client() -> GoogleClient:
    return GoogleClient(settings=DBSettings())

def get_auth_service(
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
    google_client: Annotated[GoogleClient, Depends(google_client)]
) -> AuthService:
    try:
        settings = DBSettings()
        if not settings.JWT_SECRET_KEY:
            raise ValueError("JWT_SECRET_KEY is missing in settings")

        return AuthService(user_repository=user_repository,
                           settings=settings,
                           google_client=google_client)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Auth service initialization failed: {str(e)}")


async def get_user_service(
        user_repository: Annotated[UserRepository, Depends(get_user_repository)],
        auth_service: Annotated[AuthService, Depends(get_auth_service)]
) -> UserService:
    return UserService(user_repository=user_repository, auth_service=auth_service)


async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, DBSettings().JWT_SECRET_KEY, algorithms=[DBSettings().JWT_ENCODE_ALGORITHM])
        user_id: str = payload.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id

    except JWTError:
        raise TokenNotCorrectException()



CurrentUserDep = Annotated[int, Depends(get_current_user)]
