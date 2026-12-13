from datetime import datetime
from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class Utente(Base):
    __tablename__ = "utente"

    id_utente: Mapped[int] = mapped_column(
        primary_key= True,
        autoincrement= True
    )

    nome: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable= False,
        unique= True
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable= False
    )

    data_creazione: Mapped[datetime] = mapped_column(
        DateTime,
        nullable= False,
        server_default= func.now()
    )

    veicoli: Mapped[list["Veicolo"]] = relationship(
        "Veicolo",
        back_populates="proprietario"
    )