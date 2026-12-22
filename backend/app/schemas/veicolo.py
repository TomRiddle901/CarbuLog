from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.alimentazione import AlimentazioneResponse

class VeicoloCreate(BaseModel):
    nome_personalizzato: str = Field(min_length=1, max_length=100)
    marca: str = Field(min_length=1, max_length=100)
    modello: str = Field(min_length=1, max_length=100)

    targa: str | None = Field(default=None, max_length=20)
    anno: int | None = Field(default=None, ge=1886)
    chilometraggio: int | None = Field(default=None, ge=0)

    alimentazioni: list[int] = Field(min_length=1)

class VeicoloUpdate(BaseModel):
    nome_personalizzato: str | None = Field(default=None, min_length=1, max_length=100)
    marca: str | None = Field(default=None, min_length=1, max_length=100)
    modello: str | None = Field(default=None, min_length=1, max_length=100)

    targa: str | None = Field(default=None, max_length=20)
    anno: int | None = Field(default=None, ge=1886)
    chilometraggio: int | None = Field(default=None, ge=0)

    alimentazioni: list[int] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Deve essere specificato almeno un campo")

        required_fields = {
            "nome_personalizzato",
            "marca",
            "modello",
            "alimentazioni"
        }

        for field in required_fields:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Il campo {field} non può essere Null")

        return self

class VeicoloResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_veicolo: int
    nome_personalizzato: str
    marca: str
    modello: str
    targa: str | None
    anno: int | None
    chilometraggio: int | None
    data_creazione: datetime
    alimentazioni: list[AlimentazioneResponse]