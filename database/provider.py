from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from settings import DBSettings

settings = DBSettings()
engine = create_async_engine(settings.get_url())
Session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_db_session() -> Session:
    async with Session() as session:
        yield session
