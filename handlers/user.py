from fastapi import APIRouter, Depends, HTTPException
from typing import Annotated

from dependencies import get_user_service, get_user_repository
from schema import UserCreateSchema, UserLoginSchema
from service import UserService
from repository import UserRepository
router = APIRouter(
    prefix='/user',
    tags=['user']
)


@router.post(
    '/',
    response_model=UserLoginSchema)
async def create_user(body: UserCreateSchema, user_service: Annotated[UserService, Depends(get_user_service)], user_repository: Annotated[UserRepository, Depends(get_user_repository)]):
    user = await user_repository.get_user_by_email(body.email)
    if not user:
        return await user_service.create_user(body)

    else:
        raise HTTPException(
            status_code=403,
            detail='Email already exist'
        )