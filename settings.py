from typing import Any

from pydantic_settings import BaseSettings
import os
import dotenv

dotenv.load_dotenv()


class DBSettings(BaseSettings):
    DATABASE_NAME: str = "trial"
    HOST: str = os.getenv("DB_HOST") if os.getenv("DB_HOST") is not None else "localhost"
    DB_USERNAME: str = "trial-api"
    PASSWORD: str = "password"
    DRIVER: str = "postgresql+asyncpg"
    PORT: int = 5432
    JWT_SECRET_KEY: str = 'baf452a8d4d142a85ac84eddd965dda14a8b6e0a31bcad87eedf62cd851715ed'
    JWT_ENCODE_ALGORITHM: str = 'HS256'
    GOOGLE_REDIRECT_URI: str = ''
    GOOGLE_CLIENT_ID: str = ''
    GOOGLE_SECRET_KEY: str = ''
    GOOGLE_TOKEN_URL: str = 'https://accounts.google.com/o/oauth2/token'

    def __init__(self, **values: Any):
        print("DBSettings __init__")
        super().__init__(**values)

    def get_url(self):
        return f"{self.DRIVER}://{self.DB_USERNAME}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.DATABASE_NAME}"

    @property
    def google_redirect_url(self) -> str:
        return f'https://accounts.google.com/o/oauth2/auth?response_type=code&client_id={self.GOOGLE_CLIENT_ID}&redirect_uri={self.GOOGLE_REDIRECT_URI}&scope=openid%20profile%20email&access_type=offline'
