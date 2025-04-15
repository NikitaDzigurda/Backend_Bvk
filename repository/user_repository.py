from fastapi import HTTPException, status
from dataclasses import dataclass
from sqlalchemy import insert, select
from passlib.context import CryptContext
from typing import Optional

from sqlalchemy.exc import IntegrityError

from database import get_db_session
from model import UserModel
from schema import UserCreateSchema

bcrypt_context = CryptContext(schemes=['bcrypt'], deprecated='auto')


class UserAlreadyExistsException(Exception):
    pass

@dataclass
class UserRepository:
    db_session: get_db_session

    async def create_user(self, user: UserCreateSchema) -> UserModel:
        query = insert(UserModel).values(
            email=user.email,
            hashed_password=bcrypt_context.hash(user.password)
        ).returning(UserModel.id)

        try:
            result = await self.db_session.execute(query)
        except IntegrityError:
            raise UserAlreadyExistsException

        user_id: int = result.scalar()
        await self.db_session.commit()
        return await self.get_user(user_id)

    async def get_user(self, user_id) -> Optional[UserModel]:
        query = select(UserModel).where(UserModel.id == user_id)
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> UserModel | None:
        query = select(UserModel).where(UserModel.email == email)
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
