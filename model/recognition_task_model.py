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

class RecognitionTaskModel(Base):
    __tablename__ = "recognition_tasks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    status: Mapped[RecognitionTaskStatus] = mapped_column(nullable=False, default=RecognitionTaskStatus.PENDING)
    result: Mapped[str] = mapped_column(nullable=True)
    upload_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("uploads.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("usermodel.id"), nullable=True)

    upload: Mapped["UploadModel"] = relationship(foreign_keys=[upload_id])
    user: Mapped["UserModel"] = relationship(foreign_keys=[user_id])

    def __init__(self, **kwargs):
        kwargs['id'] = kwargs.get('id', uuid4())
        super().__init__(**kwargs)
