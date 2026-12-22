from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

class RifornimentoCreate(BaseModel):
    data_ora: datetime
    tipo_alimentazione: int = Field(gt=0)

    importo_totale: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2,
    )

    quantita: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=3,
    )

    prezzo_unitario: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=4,
    )

    chilometraggio: int = Field(ge=0)

    km_ultimo_rifornimento: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=3,
    )

    completamento: Literal[
        "COMPLETO",
        "PARZIALE",
        "NON_SPECIFICATO",
    ] = "NON_SPECIFICATO"

    metodo_pagamento: Literal[
        "CONTANTI",
        "CARTA",
        "APP",
        "ALTRO",
        "NON_SPECIFICATO",
    ] | None = None

    distributore: str | None = Field(
        default=None,
        max_length=150,
    )

    indirizzo: str | None = Field(
        default=None,
        max_length=255,
    )

    identificativo_colonnina: str | None = Field(
        default=None,
        max_length=100,
    )

    tipo_ricarica: Literal["CASA", "COLONNINA"] | None = None

    note: str | None = None

class RifornimentoUpdate(BaseModel):
    veicolo_id: int | None = Field(default=None, gt=0)
    data_ora: datetime | None = None
    tipo_alimentazione: int | None = Field(default=None, gt=0)

    importo_totale: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2,
    )

    quantita: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=3,
    )

    prezzo_unitario: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=4,
    )

    chilometraggio: int | None = Field(default=None, ge=0)

    km_ultimo_rifornimento: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=3,
    )

    completamento: Literal[
        "COMPLETO",
        "PARZIALE",
        "NON_SPECIFICATO",
    ] | None = None

    metodo_pagamento: Literal[
        "CONTANTI",
        "CARTA",
        "APP",
        "ALTRO",
        "NON_SPECIFICATO",
    ] | None = None

    distributore: str | None = Field(
        default=None,
        max_length=150,
    )

    indirizzo: str | None = Field(
        default=None,
        max_length=255,
    )

    identificativo_colonnina: str | None = Field(
        default=None,
        max_length=100,
    )

    tipo_ricarica: Literal["CASA", "COLONNINA"] | None = None

    note: str | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError(
                "Deve essere specificato almeno un campo"
            )

        required_fields = {
            "veicolo_id",
            "data_ora",
            "tipo_alimentazione",
            "importo_totale",
            "chilometraggio",
            "completamento",
        }

        for field in required_fields:
            if (
                field in self.model_fields_set
                and getattr(self, field) is None
            ):
                raise ValueError(
                    f"Il campo {field} non può essere null"
                )

        return self

class RifornimentoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_rifornimento: int
    veicolo_id: int
    created_by: int
    data_ora: datetime
    tipo_alimentazione: int
    importo_totale: Decimal
    quantita: Decimal | None
    unita_misura: str | None
    prezzo_unitario: Decimal | None
    chilometraggio: int
    km_ultimo_rifornimento: Decimal | None
    completamento: str
    metodo_pagamento: str | None
    distributore: str | None
    indirizzo: str | None
    identificativo_colonnina: str | None
    tipo_ricarica: str | None
    note: str | None
    created_at: datetime
    updated_at: datetime