from pydantic_settings import BaseSettings


class DBSettings(BaseSettings):
    DATABASE_NAME: str = "trial"
    HOST: str = "localhost"
    USERNAME: str = "trial-api"
    PASSWORD: str = "password"
    DRIVER: str = "postgresql+asyncpg"
    PORT: int = 5432

    def get_url(self):
        return f"{self.DRIVER}://{self.USERNAME}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.DATABASE_NAME}"
