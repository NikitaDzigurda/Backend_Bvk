from repository import UserRepository
from service import AuthService
from schema import UserLoginSchema
from dataclasses import dataclass


@dataclass
class UserService:
    user_repository: UserRepository
    auth_service: AuthService

    async def create_user(self, email: str, password: str) -> UserLoginSchema:
        user = await self.user_repository.create_user(email=email, password=password)
        access_token = await self.auth_service.generate_access_token(user_id=user.id)
        return UserLoginSchema(id=user.id, access_token=access_token)
