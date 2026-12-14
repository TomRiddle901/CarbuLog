from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

class RifornimentoCreate(BaseModel):
    data_ora: datetime
    tipo_alimentazione: int = Field(gt=0)

    importo_totale: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    quantita: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=3)
    prezzo_unitario: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=4)

    completamento: Literal["COMPLETO", "PARZIALE", "NON_SPECIFICATO"] = "NON_SPECIFICATO"

    metodo_pagamento: Literal[
        "CONTANTI",
        "CARTA",
        "APP",
        "ALTRO",
        "NON_SPECIFICATO"
    ] | None = None

    distributore: str | None = Field(default=None, max_length=150)
    indirizzo: str | None = Field(default=None, max_length=255)

    identificativo_colonnina: str | None = Field(default=None, max_length=100)

    tipo_ricarica: Literal["CASA", "COLONNINA"] | None = None

    note: str | None = None

class RifornimentoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_rifornimento: int
    veicolo_id: int
    created_by: str

    data_ora: datetime
    tipo_alimentazione: int

    importo_totale: Decimal
    quantita: Decimal | None
    unita_misura: str | None
    prezzo_unitario: Decimal | None

    chilometraggio: int
    km_ultimo_rifornimento: Decimal | None

    completamento: str
    metodo_pagamento: str | None

    distributore: str | None
    indirizzo: str | None

    identificativo_colonnina: str | None
    tipo_ricarica: str | None

    note: str | None

    created_at: datetime
    updated_at: datetime