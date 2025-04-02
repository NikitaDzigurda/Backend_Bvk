from dataclasses import dataclass

from sqlalchemy import select, insert, update
from sqlalchemy.ext.asyncio import AsyncSession

from model.goida_model import GoidaModel


@dataclass
class GoidaRepository:
    session: AsyncSession

    async def get(self):
        query = select(GoidaModel)
        result = (await self.session.execute(query)).scalar()
        return result

    async def update(self, checkbox1, checkbox2, checkbox3, info1, info2, info3):
        query = select(GoidaModel)
        result = (await self.session.execute(query)).scalar()

        if not result:
            query = insert(GoidaModel).values(checkbox1=checkbox1, checkbox2=checkbox2, checkbox3=checkbox3, info1=info1, info2=info2, info3=info3)
            await self.session.execute(query)
            await self.session.commit()
            return

        query = update(GoidaModel).where(GoidaModel.uid == result.uid).values(checkbox1=checkbox1, checkbox2=checkbox2, checkbox3=checkbox3, info1=info1, info2=info2, info3=info3)
        await self.session.execute(query)
        await self.session.commit()
