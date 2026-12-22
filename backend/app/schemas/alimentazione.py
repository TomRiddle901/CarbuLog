from pydantic import BaseModel, ConfigDict, Field

class AlimentazioneCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=50)
    unita_predefinita: str = Field(min_length=1, max_length=10)

class AlimentazioneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_alimentazione: int
    nome: str
    unita_predefinita: str