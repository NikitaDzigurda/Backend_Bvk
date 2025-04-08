from pydantic import BaseModel


class UserCreateSchema(BaseModel):
    email: str
    password: str


class UserLoginSchema(BaseModel):
    id: str
    access_token: str
