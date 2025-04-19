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

    CHATGPT_BASE_URL: str = "https://llm.rdfai.ru/api/providers/openai/v1/chat/completions"
    CHATGPT_TOKEN: str = "bd4183cb21ae36877c864a9412789e6fe6280c3b7e1a10f34f54975148a88bf6"

    BVKGPT_BASE_URL: str = "https://bvkgpt.bvksite.com"
    BVKGPT_TOKEN: str = "sk-47a381715a1a4df0a014128a0cbb1e8c"

    CONVERSION_SERVICE_URL: str = "http://det.bvksite.com"
    CONVERSION_SERVICE_WSS: str = "ws://det.bvksite.com"

    def __init__(self, **values: Any):
        super().__init__(**values)

    def get_url(self, is_async=True):
        if is_async:
            return f"{self.DRIVER}://{self.DB_USERNAME}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.DATABASE_NAME}"
        else:
            return f"postgresql+psycopg2://{self.DB_USERNAME}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.DATABASE_NAME}"