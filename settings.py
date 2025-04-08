import os
from typing import Any

from pydantic_settings import BaseSettings


class DBSettings(BaseSettings):
    DATABASE_NAME: str = "trial"
    HOST: str = "db"
    DB_USERNAME: str = "trial-api"
    PASSWORD: str = "password"
    DRIVER: str = "postgresql+asyncpg"
    PORT: int = 5432
    SECRET_KEY: str = 'baf452a8d4d142a85ac84eddd965dda14a8b6e0a31bcad87eedf62cd851715ed'
    ALGORITHM: str = 'HS256'

    def __init__(self, **values: Any):
        print("DBSettings __init__")
        super().__init__(**values)

    def get_url(self):
        return f"{self.DRIVER}://{self.DB_USERNAME}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.DATABASE_NAME}"
