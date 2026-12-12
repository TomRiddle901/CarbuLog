from datetime import date
from decimal import Decimal
from sqlalchemy import Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class Manutenzione(Base):
    __tablename__ = "manutenzione"

    id_manutenzione: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    veicolo_id: Mapped[int] = mapped_column(
        ForeignKey("veicolo.id_veicolo"),
        nullable=False
    )

    utente_id: Mapped[int] = mapped_column(
        ForeignKey("utente.id_utente"),
        nullable=False
    )

    tipo: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    descrizione: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    data_intervento: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    chilometraggio: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    costo: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True
    )

    prossima_scadenza: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    veicolo = relationship("Veicolo")

    utente = relationship("Utente")