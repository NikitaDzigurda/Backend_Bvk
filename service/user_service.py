from repository import UserRepository
from schema import UserLoginSchema
from settings import DBSettings
from model import UserModel


from jose import jwt, JWTError
from datetime import datetime as dt, timezone, timedelta
from fastapi import HTTPException, status
from passlib.context import CryptContext

bcrypt_context = CryptContext(schemes=['bcrypt'], deprecated='auto')


class UserService:
    user_repository: UserRepository
    settings: DBSettings

    async def authenticate_user(self, email: str, password: str) -> UserModel:
        user = await self.user_repository.get_user_by_email(email)
        if not user or not bcrypt_context.verify(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return user

    async def create_user(self, email: str, password: str) -> UserLoginSchema:
        user = await self.user_repository.create_user(email=email, password=password)
        access_token = await self.generate_access_token(user_id=user.id)
        return UserLoginSchema(id=user.id, access_token=access_token)

    async def generate_access_token(self, user_id: str):
        payload = {
            "user_id": user_id,
            "exp": dt.now(timezone.utc) + timedelta(days=7)
        }
        return jwt.encode(
            payload,
            self.settings.JWT_SECRET_KEY,
            algorithm=self.settings.JWT_ENCODE_ALGORITHM
        )

    async def decode_access_token(self, token: str) -> dict:
        try:
            payload = jwt.decode(
                token,
                self.settings.JWT_SECRET_KEY,
                algorithms=[self.settings.JWT_ENCODE_ALGORITHM]
            )
            return payload

        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token is invalid or expired",
                headers={"WWW-Authenticate": "Bearer"},
            )