from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

class SpesaCreate(BaseModel):
    categoria_id: int = Field(gt=0)
    importo: Decimal = Field(ge=0, max_digits=12, decimal_places=3)
    data_spesa: date
    descrizione: str | None = None

class SpesaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_spesa: int
    veicolo_id: int
    utente_id: int
    categoria_id: int
    importo: Decimal
    data_spesa: date
    descrizione: str | None