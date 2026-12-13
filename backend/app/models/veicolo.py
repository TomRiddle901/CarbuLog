from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class Veicolo(Base):
    __tablename__ = "veicolo"

    id_veicolo: Mapped[int] = mapped_column(
        primary_key= True,
        autoincrement= True
    )

    proprietario_id: Mapped[int] = mapped_column(
        ForeignKey(
            "utente.id_utente",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    nome_personalizzato: Mapped[str] = mapped_column(
        String(100),
        nullable= False
    )

    marca: Mapped[str] = mapped_column(
        String(100),
        nullable= False
    )

    modello: Mapped[str] = mapped_column(
        String(100),
        nullable= False
    )

    targa: Mapped[str | None] = mapped_column(
        String(20),
        nullable= True
    )

    anno: Mapped[int | None] = mapped_column(
        Integer,
        nullable= True
    )

    chilometraggio: Mapped[int | None] = mapped_column(
        Integer,
        nullable= True
    )

    data_creazione: Mapped[datetime] = mapped_column(
        DateTime,
        nullable= False,
        server_default=func.now()
    )

    proprietario: Mapped["Utente"] = relationship(
        "Utente",
        back_populates="veicoli"
    )