from datetime import date
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)

class ManutenzioneCreate(BaseModel):
    tipo: str = Field(min_length=1, max_length=100)
    descrizione: str = Field(min_length=1)

    data_intervento: date

    chilometraggio: int | None = Field(default=None, ge=0)

    costo: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)

    prossima_scadenza: date | None = None

    prossimo_chilometraggio: int | None = Field(default=None, ge=0)

class ManutenzioneUpdate(BaseModel):
    tipo: str | None = Field(default=None, min_length=1, max_length=100)
    descrizione: str | None= Field(default=None, min_length=1)

    data_intervento: date | None = None

    chilometraggio: int | None = Field(default=None, ge=0)

    costo: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)

    prossima_scadenza: date | None = None

    prossimo_chilometraggio: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise  ValueError("Deve essere specificato almeno un campo")

        required_fields = {
            "tipo",
            "descrizione",
            "data_intervento"
        }

        for field in required_fields:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Il campo {field} non può essere null")

        return self

class ManutenzioneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_manutenzione: int
    veicolo_id: int
    utente_id: int
    tipo: str
    descrizione: str
    data_intervento: date
    chilometraggio: int | None
    costo: Decimal | None
    prossima_scadenza: date | None
    prossimo_chilometraggio: int | None