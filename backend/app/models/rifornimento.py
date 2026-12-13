from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Rifornimento(Base):
    __tablename__ = "rifornimento"

    __table_args__ = (
        CheckConstraint(
            "completamento IN ('COMPLETO', 'PARZIALE', 'NON_SPECIFICATO')",
            name="ck_rifornimento_completamento"
        ),
        CheckConstraint(
            "metodo_pagamento IS NULL OR metodo_pagamento IN "
            "('CONTANTI', 'CARTA', 'APP', 'ALTRO', 'NON_SPECIFICATO')",
            name="ck_rifornimento_metodo_pagamento"
        ),
        CheckConstraint(
            "tipo_ricarica IS NULL OR tipo_ricarica IN ('CASA', 'COLONNINA')",
            name="ck_rifornimento_tipo_ricarica"
        ),
        CheckConstraint(
            "importo_totale >= 0",
            name="ck_rifornimento_importo_non_negativo"
        ),
        CheckConstraint(
            "quantita IS NULL OR quantita >= 0",
            name="ck_rifornimento_quantita_non_negativa"
        ),
        CheckConstraint(
            "prezzo_unitario IS NULL OR prezzo_unitario >= 0",
            name="ck_rifornimento_prezzo_unitario_non_negativo"
        )
    )

    id_rifornimento: Mapped[int] = mapped_column(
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

    created_by: Mapped[int] = mapped_column(
        ForeignKey(
            "utente.id_utente",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    data_ora: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    tipo_alimentazione: Mapped[int] = mapped_column(
        ForeignKey(
            "alimentazione.id_alimentazione",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    importo_totale: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    quantita: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 3),
        nullable=True
    )

    unita_misura: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True
    )

    prezzo_unitario: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True
    )

    chilometraggio: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    km_ultimo_rifornimento: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 3),
        nullable=True
    )

    completamento: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    metodo_pagamento: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    distributore: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    indirizzo: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    identificativo_colonnina: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    tipo_ricarica: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now()
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    veicolo = relationship("Veicolo")

    autore = relationship("Utente")

    alimentazione = relationship("Alimentazione")