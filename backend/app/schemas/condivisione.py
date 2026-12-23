from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr

class CondivisioneCreate(BaseModel):
    email: EmailStr
    ruolo: Literal["COLLABORATORE", "LETTORE"] = "COLLABORATORE"

class CondivisioneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_condivisione: int
    utente_id: int
    veicolo_id: int
    ruolo: str
    stato: str
    data_invito: datetime
    data_inizio: datetime | None
    data_fine: datetime | None