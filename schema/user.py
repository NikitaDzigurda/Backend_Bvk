from pydantic import BaseModel


class UserCreateSchema(BaseModel):
    email: str
    password: str | None = None
    provider: str | None = None
    provider_id: str | None = None


class UserGoogleLoginSchema(BaseModel):
    provider_id: str
    google_access_token: str


class UserLoginSchema(BaseModel):
    id: int
    access_token: str
