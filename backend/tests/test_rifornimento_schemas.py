
from datetime import datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.rifornimento import (
    RifornimentoCreate,
    RifornimentoUpdate,
    RifornimentoResponse,
)


# --------------------------------------------------
# RIFORNIMENTO CREATE
# --------------------------------------------------

def dati_creazione_validi():
    return {
        "data_ora": datetime(2026, 12, 17, 10, 30),
        "tipo_alimentazione": 1,
        "importo_totale": Decimal("40.00"),
        "quantita": Decimal("25.000"),
        "prezzo_unitario": Decimal("1.6000"),
        "chilometraggio": 50000,
        "completamento": "COMPLETO",
    }


def test_creazione_rifornimento_valido():
    rifornimento = RifornimentoCreate(**dati_creazione_validi())

    assert rifornimento.importo_totale == Decimal("40.00")
    assert rifornimento.chilometraggio == 50000


def test_creazione_senza_chilometraggio():
    dati = dati_creazione_validi()
    dati.pop("chilometraggio")

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


def test_creazione_con_tipo_alimentazione_non_valido():
    dati = dati_creazione_validi()
    dati["tipo_alimentazione"] = 0

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


def test_creazione_con_importo_negativo():
    dati = dati_creazione_validi()
    dati["importo_totale"] = Decimal("-1.00")

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


def test_creazione_con_quantita_negativa():
    dati = dati_creazione_validi()
    dati["quantita"] = Decimal("-1.000")

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


def test_creazione_con_prezzo_unitario_negativo():
    dati = dati_creazione_validi()
    dati["prezzo_unitario"] = Decimal("-1.0000")

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


def test_creazione_con_importo_con_troppi_decimali():
    dati = dati_creazione_validi()
    dati["importo_totale"] = Decimal("10.123")

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


def test_creazione_con_quantita_con_troppi_decimali():
    dati = dati_creazione_validi()
    dati["quantita"] = Decimal("10.1234")

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


def test_creazione_con_prezzo_con_troppi_decimali():
    dati = dati_creazione_validi()
    dati["prezzo_unitario"] = Decimal("1.12345")

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


@pytest.mark.parametrize(
    "completamento",
    ["COMPLETO", "PARZIALE", "NON_SPECIFICATO"]
)
def test_creazione_con_completamento_valido(completamento):
    dati = dati_creazione_validi()
    dati["completamento"] = completamento

    rifornimento = RifornimentoCreate(**dati)

    assert rifornimento.completamento == completamento


def test_creazione_con_completamento_non_valido():
    dati = dati_creazione_validi()
    dati["completamento"] = "INVALIDO"

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


@pytest.mark.parametrize(
    "metodo",
    ["CONTANTI", "CARTA", "APP", "ALTRO", "NON_SPECIFICATO"]
)
def test_creazione_con_metodo_pagamento_valido(metodo):
    dati = dati_creazione_validi()
    dati["metodo_pagamento"] = metodo

    rifornimento = RifornimentoCreate(**dati)

    assert rifornimento.metodo_pagamento == metodo


def test_creazione_con_metodo_pagamento_non_valido():
    dati = dati_creazione_validi()
    dati["metodo_pagamento"] = "BITCOIN"

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


@pytest.mark.parametrize(
    "tipo",
    ["CASA", "COLONNINA"]
)
def test_creazione_con_tipo_ricarica_valido(tipo):
    dati = dati_creazione_validi()
    dati["tipo_ricarica"] = tipo

    rifornimento = RifornimentoCreate(**dati)

    assert rifornimento.tipo_ricarica == tipo


def test_creazione_con_tipo_ricarica_non_valido():
    dati = dati_creazione_validi()
    dati["tipo_ricarica"] = "FAST"

    with pytest.raises(ValidationError):
        RifornimentoCreate(**dati)


def test_creazione_con_campi_facoltativi_assenti():
    dati = {
        "data_ora": datetime(2026, 12, 17, 10, 30),
        "tipo_alimentazione": 1,
        "importo_totale": Decimal("20.00"),
        "chilometraggio": 1000,
    }

    rifornimento = RifornimentoCreate(**dati)

    assert rifornimento.quantita is None
    assert rifornimento.prezzo_unitario is None
    assert rifornimento.metodo_pagamento is None
    assert rifornimento.tipo_ricarica is None


# --------------------------------------------------
# RIFORNIMENTO UPDATE
# --------------------------------------------------

def test_modifica_rifornimento_valida():
    rifornimento = RifornimentoUpdate(
        importo_totale=Decimal("50.00"),
        quantita=Decimal("30.000"),
    )

    assert rifornimento.importo_totale == Decimal("50.00")
    assert rifornimento.quantita == Decimal("30.000")


def test_modifica_rifornimento_senza_campi():
    with pytest.raises(ValidationError):
        RifornimentoUpdate()


def test_modifica_con_importo_negativo():
    with pytest.raises(ValidationError):
        RifornimentoUpdate(importo_totale=Decimal("-1.00"))


def test_modifica_con_quantita_negativa():
    with pytest.raises(ValidationError):
        RifornimentoUpdate(quantita=Decimal("-1.000"))


def test_modifica_con_prezzo_negativo():
    with pytest.raises(ValidationError):
        RifornimentoUpdate(prezzo_unitario=Decimal("-1.0000"))


def test_modifica_con_chilometraggio_negativo():
    with pytest.raises(ValidationError):
        RifornimentoUpdate(chilometraggio=-1)


def test_modifica_con_tipo_alimentazione_non_valido():
    with pytest.raises(ValidationError):
        RifornimentoUpdate(tipo_alimentazione=0)


def test_modifica_con_valori_facoltativi_null():
    rifornimento = RifornimentoUpdate(
        quantita=None,
        prezzo_unitario=None,
        metodo_pagamento=None,
        tipo_ricarica=None,
        note=None,
    )

    assert rifornimento.quantita is None
    assert rifornimento.prezzo_unitario is None
    assert rifornimento.note is None


def test_modifica_accetta_veicolo_id():
    dati = RifornimentoUpdate(veicolo_id=2)

    assert dati.veicolo_id == 2


def test_modifica_non_accetta_veicolo_id_zero():
    with pytest.raises(ValidationError):
        RifornimentoUpdate(veicolo_id=0)


def test_modifica_non_accetta_veicolo_id_null():
    with pytest.raises(ValidationError):
        RifornimentoUpdate(veicolo_id=None)

# --------------------------------------------------
# RIFORNIMENTO RESPONSE
# --------------------------------------------------

def test_risposta_rifornimento_valida():
    dati = {
        "id_rifornimento": 1,
        "veicolo_id": 2,
        "created_by": 3,
        "data_ora": datetime(2026, 12, 17, 10, 30),
        "tipo_alimentazione": 1,
        "importo_totale": Decimal("40.00"),
        "quantita": Decimal("25.000"),
        "unita_misura": "L",
        "prezzo_unitario": Decimal("1.6000"),
        "chilometraggio": 50000,
        "km_ultimo_rifornimento": None,
        "completamento": "COMPLETO",
        "metodo_pagamento": "CARTA",
        "distributore": "Distributore",
        "indirizzo": "Via Roma",
        "identificativo_colonnina": None,
        "tipo_ricarica": None,
        "note": None,
        "created_at": datetime(2026, 12, 17, 10, 30),
        "updated_at": datetime(2026, 12, 17, 10, 30),
    }

    rifornimento = RifornimentoResponse(**dati)

    assert rifornimento.id_rifornimento == 1
    assert rifornimento.created_by == 3
    assert rifornimento.unita_misura == "L"


def test_risposta_rifornimento_created_by_deve_essere_intero():
    dati = {
        "id_rifornimento": 1,
        "veicolo_id": 2,
        "created_by": "utente",
        "data_ora": datetime(2026, 12, 17, 10, 30),
        "tipo_alimentazione": 1,
        "importo_totale": Decimal("40.00"),
        "quantita": None,
        "unita_misura": None,
        "prezzo_unitario": None,
        "chilometraggio": 50000,
        "km_ultimo_rifornimento": None,
        "completamento": "COMPLETO",
        "metodo_pagamento": None,
        "distributore": None,
        "indirizzo": None,
        "identificativo_colonnina": None,
        "tipo_ricarica": None,
        "note": None,
        "created_at": datetime(2026, 12, 17, 10, 30),
        "updated_at": datetime(2026, 12, 17, 10, 30),
    }

    with pytest.raises(ValidationError):
        RifornimentoResponse(**dati)