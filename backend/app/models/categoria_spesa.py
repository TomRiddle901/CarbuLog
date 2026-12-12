from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class CategoriaSpesa(Base):
    __tablename__ = "categoria_spesa"

    id_categoria: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    categoria_padre_id: Mapped[int | None] = mapped_column(
        ForeignKey("categoria_spesa.id_categoria"),
        nullable=True
    )

    nome: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    descrizione: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    categoria_padre: Mapped[str | None] = mapped_column(
        String,
        nullable=False
    )

    sottocategorie = relationship(
        "CategoriaSpesa",
        back_populates="categoria_padre"
    )