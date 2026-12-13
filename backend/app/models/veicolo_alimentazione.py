from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

class VeicoloAlimentazione(Base):
    __tablename__ = "veicolo_alimentazione"

    veicolo_id: Mapped[int] = mapped_column(
        ForeignKey(
            "veicolo.id_veicolo",
            ondelete="CASCADE"
        ),
        primary_key=True
    )

    alimentazione_id: Mapped[int] = mapped_column(
        ForeignKey(
            "alimentazione.id_alimentazione",
            ondelete="RESTRICT"
        ),
        primary_key=True
    )

    veicolo = relationship("Veicolo")

    alimentazione = relationship("Alimentazione")