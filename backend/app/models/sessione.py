from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class Sessione(Base):
    __tablename__ = "sessione"

    __table_args__ = (
        UniqueConstraint(
            "refresh_token_hash",
            name="uq_sessione_refresh_token_hash"
        ),
    )

    id_sessione: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    utente_id: Mapped[int] = mapped_column(
        ForeignKey(
            "utente.id_utente",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    refresh_token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )

    data_creazione: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now()
    )

    data_scadenza: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    ultimo_utilizzo: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    data_revoca: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    utente = relationship("Utente")