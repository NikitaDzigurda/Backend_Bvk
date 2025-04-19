import uuid
from typing import Optional

from pydantic import BaseModel, UUID4

from model.recognition_task_model import RecognitionTaskStatus, AnalysisMode, AnalysisModel


class RecognitionTaskSchema(BaseModel):
    id: uuid.UUID
    result: str
    status: RecognitionTaskStatus
    upload_id: uuid.UUID

class TaskStartOptions(BaseModel):
    analysis_mode: Optional[AnalysisMode] = None
    model: Optional[AnalysisModel] = None
    create_tags: Optional[bool] = None
    create_summary: Optional[bool] = None
    create_annotations: Optional[bool] = None
    create_ideas: Optional[bool] = None
    prompt: Optional[str] = None
