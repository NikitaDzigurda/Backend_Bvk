from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class GoidaModel(Base):
    __tablename__ = "goida"

    uid: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    checkbox1: Mapped[bool] = mapped_column()
    checkbox2: Mapped[bool] = mapped_column()
    checkbox3: Mapped[bool] = mapped_column()
    info1: Mapped[str] = mapped_column(nullable=False)
    info2: Mapped[str] = mapped_column(nullable=False)
    info3: Mapped[str] = mapped_column(nullable=False)
