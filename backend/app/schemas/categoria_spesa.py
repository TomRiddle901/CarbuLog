from pydantic import BaseModel, ConfigDict, Field

class CategoriaSpesaCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=200)
    descrizione: str | None = None
    categoria_padre_id: int | None = Field(default=None, gt=0)

class CategoriaSpesaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_categoria: int
    utente_id: int | None
    categoria_padre_id: int | None
    nome: str
    descrizione: str | None