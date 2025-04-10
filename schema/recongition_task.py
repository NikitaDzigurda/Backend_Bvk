import uuid

from pydantic import BaseModel, UUID4

from model.recognition_task_model import RecognitionTaskStatus


class RecognitionTaskSchema(BaseModel):
    id: uuid.UUID
    result: str
    status: RecognitionTaskStatus
    upload_id: uuid.UUID
