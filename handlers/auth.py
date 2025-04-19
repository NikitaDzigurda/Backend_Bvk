from http.client import responses

from fastapi import APIRouter, Depends, HTTPException
from typing import Annotated
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import RedirectResponse

from repository import UserRepository
from schema import UserLoginSchema, UserSchema
from service import AuthService
from dependencies import get_auth_service, CurrentUserDep, get_user_repository
from exception import UserNotFoundedException, UserNotCorrectPasswordException
router = APIRouter(prefix="/auth", tags=['auth'])

class UserLoginResponseSchema:
    token: str

@router.post(
    '/login',
    response_model=UserLoginSchema,
    description="Authorize user with a given email and password and respond with JWT token",
    responses={
        "404": {
            "description": "User not found"
        },
        "401": {
            "description": "Wrong password or username"
        }
    }
)
async def login(
    body: UserSchema,
    auth_service: Annotated[AuthService, Depends(get_auth_service)]
):

    try:
        return await auth_service.login(body.email, body.password)

    except UserNotFoundedException as e:
        raise HTTPException(
            status_code=404,
            detail=e.detail)

    except UserNotCorrectPasswordException as e:
        raise HTTPException(
            status_code=401,
            detail=e.detail
        )


@router.post("/token", description="Retrieve token given email and password (swagger doc auth)")
async def token(
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()]
):

    user_dict = await auth_service.login(form_data.username, form_data.password)
    return {"access_token": user_dict.access_token, "token_type": "bearer"}


@router.get('/validation', description="Validate the token sent in headers", responses={
    "404": {
        "description": "User not found with the given token"
    }
})
async def validate_token(user_id: CurrentUserDep, user_repository: Annotated[UserRepository, Depends(get_user_repository)]):
    if await user_repository.get_user(user_id=user_id):
        return {
            'status': 'User exists!'
        }

    else:
        raise HTTPException(
            status_code=404,
            detail='No user with this token'
        )
