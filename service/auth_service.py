from repository import UserRepository
from settings import DBSettings
from model import UserModel
from schema import UserLoginSchema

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

    async def login(self, email: str, password: str) -> UserLoginSchema:
        user = await self.user_repository.get_user_by_email(email)
        self._validate_user_credentials(user, password)

        access_token = await self.generate_access_token(user_id=user.id)
        return UserLoginSchema(user_id=user.id, access_token=access_token)

    @staticmethod
    def _validate_user_credentials(user: UserModel, password: str):
        if not user or not bcrypt_context.verify(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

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

