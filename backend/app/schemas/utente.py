from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

class UtenteCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    email: str = EmailStr
    password: str = Field(min_length=0, max_length=128)

class UtenteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_utete: int
    nome: str
    email: EmailStr
    data_creazione: datetime