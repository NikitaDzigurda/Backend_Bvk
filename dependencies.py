from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database.provider import get_db_session
from repository import GoidaRepository


def get_goida_repository(session: Annotated[AsyncSession, Depends(get_db_session)]) -> GoidaRepository:
    return GoidaRepository(session=session)


GoidaRepositoryDep = Annotated[GoidaRepository, Depends(get_goida_repository)]

