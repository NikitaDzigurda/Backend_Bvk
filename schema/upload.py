import uuid

from pydantic import BaseModel


class UploadSchema(BaseModel):
    id: uuid.UUID
