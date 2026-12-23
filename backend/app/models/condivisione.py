from datetime import datetime
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class Condivisione(Base):
    __tablename__ = "condivisione"

    __table_args__ = (
        UniqueConstraint(
            "utente_id",
            "veicolo_id",
            name="uq_condivisione_utente_veicolo"
        ),
        CheckConstraint(
            "ruolo IN ('COLLABORATORE', 'LETTORE')",
            name="ck_condivisione_ruolo"
        ),
        CheckConstraint(
            "stato IN ('IN_ATTESA', 'ATTIVA', 'REVOCATA')",
            name="ck_condivisione_stato"
        )
    )

    id_condivisione: Mapped[int] = mapped_column(
        primary_key= True,
        autoincrement= True
    )

    utente_id: Mapped[int] = mapped_column(
        ForeignKey(
            "utente.id_utente",
            ondelete="CASCADE"
        ),
        nullable= False
    )

    veicolo_id: Mapped[int] = mapped_column(
        ForeignKey(
            "veicolo.id_veicolo",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    ruolo: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="COLLABORATORE"
    )

    stato: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    data_inizio: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    data_fine: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    data_invito: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    utente = relationship("Utente")

    veicolo = relationship("Veicolo")