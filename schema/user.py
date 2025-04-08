from pydantic import BaseModel


class UserLoginSchema(BaseModel):
    id: str
    access_token: str


class UserCreateSchema(BaseModel):
    name: str
    email: str
    password: str
