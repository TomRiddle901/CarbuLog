from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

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
