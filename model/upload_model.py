import uuid
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import UUID, Uuid, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base

if TYPE_CHECKING:
    from model import UserModel


class UploadModel(Base):
    __tablename__ = "uploads"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(nullable=False)
    content_type: Mapped[str] = mapped_column(nullable=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("usermodel.id"), nullable=True)

    user: Mapped["UserModel"] = relationship(foreign_keys=[user_id])

    def __init__(self, **kwargs):
        kwargs['id'] = kwargs.get('id', uuid4())
        super().__init__(**kwargs)
