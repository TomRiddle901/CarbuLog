from datetime import date
from sqlalchemy import Date, ForeignKey, Integer, String, CheckConstraint, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class Promemoria(Base):
    __tablename__ = "promemoria"

    __table_args__ = (
        CheckConstraint(
            "stato IN ('ATTIVO', 'COMPLETATO', 'ARCHIVIATO')",
            name="ck_promemoria_stato"
        ),
        CheckConstraint(
            "data_scadenza IS NOT NULL OR chilometraggio_scadenza IS NOT NULL",
            name="ck_promemoria_almeno_una_scadenza"
        ),
        CheckConstraint(
            "chilometraggio_scadenza IS NULL OR chilometraggio_scadenza >= 0",
            name="ck_promemoria_chilometraggio_non_negativo"
        ),
    )

    id_promemoria: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    veicolo_id: Mapped[int] = mapped_column(
        ForeignKey(
            "veicolo.id_veicolo",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    utente_id: Mapped[int] = mapped_column(
        ForeignKey(
            "utente.id_utente",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    titolo: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    descrizione: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    data_scadenza: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    chilometraggio_scadenza: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    stato: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="ATTIVO"
    )

    veicolo = relationship("Veicolo")

    utente = relationship("Utente")