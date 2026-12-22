from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

class UtenteCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UtenteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_utente: int
    nome: str
    email: EmailStr
    data_creazione: datetime