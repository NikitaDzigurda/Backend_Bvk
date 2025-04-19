import enum
import uuid
from uuid import uuid4
from typing import TYPE_CHECKING

from sqlalchemy import UUID, ForeignKey, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base

if TYPE_CHECKING:
    from model import UserModel, UploadModel


class RecognitionTaskStatus(enum.Enum):
    PENDING = 0
    PROCESSING = 1
    COMPLETE = 2
    FAILED = 3


class AnalysisMode(str, enum.Enum):
    TEXT_ONLY = "text_only"
    IMAGES = "images"


class AnalysisModel(str, enum.Enum):
    CHATGPT = "chatgpt"
    BVKGPT = "bvkgpt"


class RecognitionTaskModel(Base):
    __tablename__ = "recognition_tasks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    status: Mapped[RecognitionTaskStatus] = mapped_column(nullable=False, default=RecognitionTaskStatus.PENDING)
    result: Mapped[str] = mapped_column(nullable=True)
    analysis_mode: Mapped[AnalysisMode] = mapped_column(nullable=True)
    model: Mapped[AnalysisModel] = mapped_column(nullable=True)
    create_tags: Mapped[bool] = mapped_column(nullable=True)
    create_summary: Mapped[bool] = mapped_column(nullable=True)
    create_structure: Mapped[bool] = mapped_column(nullable=True)
    create_ideas: Mapped[bool] = mapped_column(nullable=True)
    prompt: Mapped[str] = mapped_column(nullable=True)
    upload_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("uploads.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("usermodel.id"), nullable=True)

    upload: Mapped["UploadModel"] = relationship(foreign_keys=[upload_id])
    user: Mapped["UserModel"] = relationship(foreign_keys=[user_id])

    def __init__(self, **kwargs):
        kwargs['id'] = kwargs.get('id', uuid4())
        super().__init__(**kwargs)
