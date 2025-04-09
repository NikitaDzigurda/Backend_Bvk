from fastapi import APIRouter, Depends, HTTPException
from typing import Annotated
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import RedirectResponse

from schema import UserLoginSchema, UserCreateSchema
from service import AuthService
from dependencies import get_auth_service

router = APIRouter(prefix="/auth", tags=['auth'])


@router.post(
    '/login',
    response_model=UserLoginSchema
)
async def login(
        body: UserCreateSchema,
        auth_service: Annotated[AuthService, Depends(get_auth_service)]
):

    try:
        return await auth_service.login(body.email, body.password)

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
