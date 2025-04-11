from repository import UserRepository
from settings import DBSettings
from model import UserModel
from schema import UserLoginSchema
from exception import UserNotFoundedException, UserNotCorrectPasswordException, TokenNotCorrectException
from dataclasses import dataclass
from jose import jwt, JWTError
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
        return UserLoginSchema(id=user.id, access_token=access_token)

    async def authorize(self, token: str):
        try:
            payload = jwt.decode(token, DBSettings().JWT_SECRET_KEY, algorithms=[DBSettings().JWT_ENCODE_ALGORITHM])
            user_id: str = payload.get("user_id")
            if not user_id:
                raise TokenNotCorrectException

            user = await self.user_repository.get_user(user_id)
            if not user:
                raise TokenNotCorrectException

            return user
        except JWTError:
            raise TokenNotCorrectException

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

