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
    ML_SERVICE_URL: str = "https://det.bvksite.com"
    ML_SERVICE_URL_WSS: str = "wss://det.bvksite.com"
    ML_SERVICE_LOGIN: str = "aboba"
    ML_SERVICE_PASSWORD: str = "thebestabobapassword"

    def __init__(self, **values: Any):
        super().__init__(**values)

    def get_url(self, is_async=True):
        if is_async:
            return f"{self.DRIVER}://{self.DB_USERNAME}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.DATABASE_NAME}"
        else:
            return f"postgresql+psycopg2://{self.DB_USERNAME}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.DATABASE_NAME}"