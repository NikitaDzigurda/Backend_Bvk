from repository import UserRepository
from settings import DBSettings
from model import UserModel
from schema import UserLoginSchema, UserCreateSchema
from exception import UserNotFoundedException, UserNotCorrectPasswordException, UserAlreadyExistException
from client import GoogleClient

from dataclasses import dataclass
from jose import jwt
from datetime import datetime as dt, timezone, timedelta
from fastapi import HTTPException, status
from passlib.context import CryptContext

bcrypt_context = CryptContext(schemes=['bcrypt'], deprecated='auto')


@dataclass
class AuthService:
    user_repository: UserRepository
    settings: DBSettings
    google_client: GoogleClient

    async def get_google_redirect_url(self):
        return self.settings.google_redirect_url

    async def google_auth(self, code: str) -> UserLoginSchema:
        user_data = self.google_client.get_user_info(code)

        if user := await self.user_repository.get_user_by_email(email=user_data.email):
            access_token = self.generate_access_token(user_id=user.id)
            return UserLoginSchema(id=user.id, access_token=access_token)

        create_user_data = UserCreateSchema(
            email=user.email,
            provider='google',
            provider_id=user_data.id
        )
        created_user = await self.user_repository.create_user(create_user_data)
        access_token = await self.generate_access_token(user_id=created_user.id)
        return UserLoginSchema(id=created_user.id, access_token=access_token)

    async def login(self, email: str, password: str) -> UserLoginSchema:
        user = await self.user_repository.get_user_by_email(email)

        if user.provider == 'email':
            self._validate_user_credentials(user, password)
            access_token = await self.generate_access_token(user_id=user.id)
            return UserLoginSchema(id=user.id, access_token=access_token)

        elif user.provider == 'google':
            raise UserAlreadyExistException()

    @staticmethod
    def _validate_user_credentials(user: UserModel, password: str):
        if not user:
            raise UserNotFoundedException()

        if not bcrypt_context.verify(password, user.hashed_password):
            raise UserNotCorrectPasswordException()

    async def generate_access_token(self, user_id: int):
        payload = {
            "user_id": user_id,
            "exp": dt.now(timezone.utc) + timedelta(days=7)
        }
        return jwt.encode(
            payload,
            self.settings.JWT_SECRET_KEY,
            algorithm=self.settings.JWT_ENCODE_ALGORITHM
        )

