from datetime import datetime
from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

class Utente(Base):
    __tablename__ = "utente"

    id_utente: Mapped[int] = mapped_column(
        primary_key= True,
        autoincrement= True
    )

    nome: Mapped[str] = mapped_column(
        String,
        nullable= False,
        unique= True
    )

    email: Mapped[str] = mapped_column(
        String,
        nullable= False,
        unique= True
    )

    password_hash: Mapped[str] = mapped_column(
        String,
        nullable= False
    )

    data_creazione: Mapped[datetime] = mapped_column(
        DateTime,
        nullable= False,
        server_default= func.now()
    )