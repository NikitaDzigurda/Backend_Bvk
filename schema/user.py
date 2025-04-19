from pydantic import BaseModel


class UserSchema(BaseModel):
    email: str
    password: str


class UserLoginSchema(BaseModel):
    access_token: str
