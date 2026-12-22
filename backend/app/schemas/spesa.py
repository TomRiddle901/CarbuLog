from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

class SpesaCreate(BaseModel):
    categoria_id: int = Field(gt=0)
    importo: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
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

class SpesaUpdate(BaseModel):
    categoria_id: int | None = Field(default=None, gt=0)
    importo: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    data_spesa: date | None = None
    descrizione: str | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Deve essere specificato almeno un campo")

        required_fields = {
            "categoria_id",
            "data_spesa",
            "importo"
        }

        for field in required_fields:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Il campo {field} non può essere null")

        return self