from datetime import datetime
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

class Spesa(Base):
    __tablename__ = "spesa"

    id_spesa: Mapped[int] = mapped_column(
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

    categoria_id: Mapped[int] = mapped_column(
        ForeignKey("categoria_spesa.id_categoria_spesa"),
        nullable=False
    )

    importo: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    data_spesa: Mapped[datetime] = mapped_column(
        Date,
        nullable=False
    )

    descrizione: Mapped[str] = mapped_column(
        String,
        nullable=False
    )