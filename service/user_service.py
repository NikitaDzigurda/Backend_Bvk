from fastapi import HTTPException

from repository import UserRepository
from service import AuthService
from schema import UserLoginSchema, UserCreateSchema
from dataclasses import dataclass


@dataclass
class UserService:
    user_repository: UserRepository
    auth_service: AuthService

    async def create_user(self, user_data: UserCreateSchema) -> UserLoginSchema:
        user = await self.user_repository.create_user(user_data)
        access_token = await self.auth_service.generate_access_token(user_id=user.id)
        return UserLoginSchema(id=user.id, access_token=access_token)
