from sqlalchemy import ForeignKey, String, UniqueConstraint, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class CategoriaSpesa(Base):
    __tablename__ = "categoria_spesa"

    __table_args__ = (
        UniqueConstraint(
            "utente_id",
            "categoria_padre_id",
            "nome",
            name="uq_categoria_spesa_utente_padre_nome"
        ),
    )

    id_categoria: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    utente_id: Mapped[int | None] = mapped_column(
        ForeignKey("utente.id_utente", ondelete="RESTRICT"),
        nullable=True
    )

    categoria_padre_id: Mapped[int | None] = mapped_column(
        ForeignKey("categoria_spesa.id_categoria", ondelete="RESTRICT"),
        nullable=True
    )

    nome: Mapped[str] = mapped_column(
        String(200, collation="utf8mb4_uca1400_as_ci"),
        nullable=False
    )

    descrizione: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    categoria_padre: Mapped["CategoriaSpesa | None"] = relationship(
        "CategoriaSpesa",
        remote_side="CategoriaSpesa.id_categoria",
        back_populates="sottocategorie"
    )

    sottocategorie: Mapped[list["CategoriaSpesa"]] = relationship(
        "CategoriaSpesa",
        back_populates="categoria_padre"
    )