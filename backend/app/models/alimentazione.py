from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

class Alimentazione(Base):
    __tablename__ = "alimentazione"

    id_alimentazione: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    nome: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True
    )

    unita_predefinita: Mapped[str] = mapped_column(
        String(10),
        nullable=False
    )