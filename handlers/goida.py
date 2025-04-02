
from fastapi import APIRouter, HTTPException
from model import GoidaModel
from schema import GoidaSchema
from repository import GoidaRepository
from dependencies import GoidaRepositoryDep

router = APIRouter(
    prefix='/goida',
    tags=['goida']
)


@router.post('/')
async def post_goida(goida_schema: GoidaSchema, goida_rep: GoidaRepositoryDep):
    await goida_rep.update(
        goida_schema.checkbox1,
        goida_schema.checkbox2,
        goida_schema.checkbox3,
        goida_schema.info1,
        goida_schema.info2,
        goida_schema.info3
    )
    return 'Goida success!'


@router.get('/', response_model=GoidaSchema)
async def get_goida(goida_rep: GoidaRepositoryDep):
    result = await goida_rep.get()
    if not result:
        raise HTTPException(status_code=404, detail="No data uploaded")

    return result
