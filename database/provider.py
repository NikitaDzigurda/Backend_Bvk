from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.orm import sessionmaker

from settings import DBSettings

settings = DBSettings()
engine = create_async_engine(settings.get_url())
async_session = sessionmaker(engine, class_=AsyncEngine)

async def get_db_session():
    async with async_session() as session:
        yield session
