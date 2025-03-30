from pydantic import BaseModel


class Goida(BaseModel):
    checkbox1: bool
    checkbox2: bool
    checkbox3: bool
    info1: str
    info2: str
    info3: str

