from fastapi import APIRouter, Depends, HTTPException
from typing import Annotated

from starlette import status

from dependencies import get_user_service
from repository.user_repository import UserAlreadyExistsException
from schema import UserCreateSchema, UserLoginSchema
from service import UserService

router = APIRouter(
    prefix='/user',
    tags=['user']
)


@router.post('/', response_model=UserLoginSchema, description="Create a user with a given email and password", responses={
        "401": {
            "description": "Unable to create user because user with same email already exists"
        }
    })
async def create_user(body: UserCreateSchema, user_service: Annotated[UserService, Depends(get_user_service)]):
    try:
        return await user_service.create_user(body)
    except UserAlreadyExistsException:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User with the same email already exists")
