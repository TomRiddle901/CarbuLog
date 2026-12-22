from datetime import date
from pydantic import BaseModel, ConfigDict, Field, model_validator

class PromemoriaCreate(BaseModel):
    titolo: str = Field(min_length=1, max_length=150)
    descrizione: str | None = None
    data_scadenza: date | None = None
    chilometraggio_scadenza: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_scadenza(self):
        if self.data_scadenza is None and self.chilometraggio_scadenza is None:
            raise ValueError("Deve essere specificata almeno una scadenza")

        return self

class PromemoriaUpdate(BaseModel):
    titolo: str | None = Field(default=None, min_length=1, max_length=150)
    descrizione: str | None = None
    data_scadenza: date | None = None
    chilometraggio_scadenza: int | None = Field(default=None, ge=0)
    stato: str | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Deve essere specificato almeno un campo")

        if "titolo" in self.model_fields_set and self.titolo is None:
            raise ValueError("Il titolo non può essere null")

        if "stato" in self.model_fields_set:
            if self.stato not in {"ATTIVO", "COMPLETATO", "ARCHIVIATO"}:
                raise ValueError("Stato del promemoria non valido")

        if (
            "data_scadenza" in self.model_fields_set
            and self.data_scadenza is None
            and "chilometraggio_scadenza" in self.model_fields_set
            and self.chilometraggio_scadenza is None
        ):
            raise ValueError("Deve essere specificata almeno una scadenza")

        return self

class PromemoriaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_promemoria: int
    veicolo_id: int
    utente_id: int
    titolo: str
    descrizione: str | None
    data_scadenza: date | None
    chilometraggio_scadenza: int | None
    stato: str