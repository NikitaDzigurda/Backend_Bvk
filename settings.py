from pydantic_settings import BaseSettings


class DBSettings(BaseSettings):
    DATABASE_NAME = "trial"
    HOST = "localhost"
    USER = "trial-api"
    PASSWORD = "password"
    DRIVER = "postgresql+asyncpg"
    PORT = 5432

    def get_url(self):
        return f"{self.DRIVER}://{self.USER}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.DATABASE_NAME}"
