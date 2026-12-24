from datetime import datetime
from decimal import Decimal

import pytest
from fastapi import HTTPException

from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.alimentazione import Alimentazione
from app.models.veicolo_alimentazione import VeicoloAlimentazione
from app.models.rifornimento import Rifornimento

from app.schemas.rifornimento import (
    RifornimentoCreate,
    RifornimentoUpdate,
)

from app.services import rifornimento_service


# --------------------------------------------------
# HELPER
# --------------------------------------------------

def crea_utente(db, email="utente@example.com"):
    utente = Utente(
        nome="Utente test",
        email=email,
        password_hash="hash_test",
    )
    db.add(utente)
    db.flush()
    return utente


def crea_veicolo(db, proprietario, nome="Auto test"):
    veicolo = Veicolo(
        proprietario_id=proprietario.id_utente,
        nome_personalizzato=nome,
        marca="Fiat",
        modello="Panda",
    )
    db.add(veicolo)
    db.flush()
    return veicolo


def crea_alimentazione(db, nome="Benzina", unita="L"):
    alimentazione = Alimentazione(
        nome=nome,
        unita_predefinita=unita,
    )
    db.add(alimentazione)
    db.flush()
    return alimentazione


def associa_alimentazione(db, veicolo, alimentazione):
    associazione = VeicoloAlimentazione(
        veicolo_id=veicolo.id_veicolo,
        alimentazione_id=alimentazione.id_alimentazione,
    )
    db.add(associazione)
    db.flush()
    return associazione


def crea_condivisione(db, utente, veicolo, stato="ATTIVA"):
    condivisione = Condivisione(
        utente_id=utente.id_utente,
        veicolo_id=veicolo.id_veicolo,
        stato=stato,
        data_invito=datetime(2026, 12, 17, 10, 0),
        data_inizio=(
            datetime(2026, 12, 17, 10, 0)
            if stato == "ATTIVA"
            else None
        ),
    )
    db.add(condivisione)
    db.flush()
    return condivisione


def crea_rifornimento(
    db,
    veicolo,
    utente,
    alimentazione,
    importo="40.00",
    quantita="10.000",
    prezzo="4.0000",
    tipo_ricarica=None,
    data_ora=None,
    chilometraggio=50000,
):
    rifornimento = Rifornimento(
        veicolo_id=veicolo.id_veicolo,
        created_by=utente.id_utente,
        data_ora=(
            data_ora
            if data_ora is not None
            else datetime(2026, 12, 17, 10, 30)
        ),
        tipo_alimentazione=alimentazione.id_alimentazione,
        importo_totale=Decimal(importo),
        quantita=(
            Decimal(quantita)
            if quantita is not None
            else None
        ),
        unita_misura=alimentazione.unita_predefinita,
        prezzo_unitario=(
            Decimal(prezzo)
            if prezzo is not None
            else None
        ),
        chilometraggio=chilometraggio,
        completamento="COMPLETO",
        tipo_ricarica=tipo_ricarica,
    )
    db.add(rifornimento)
    db.flush()
    return rifornimento


def crea_dati_base(db):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)
    benzina = crea_alimentazione(db)
    associa_alimentazione(db, veicolo, benzina)

    return proprietario, veicolo, benzina


def crea_dati_elettrici(db, veicolo):
    elettricita = crea_alimentazione(
        db,
        nome="Elettrica",
        unita="kWh",
    )
    associa_alimentazione(db, veicolo, elettricita)
    return elettricita


def crea_dati_richiesta(
    alimentazione_id,
    importo="40.00",
    quantita="10.000",
    data_ora=None,
    chilometraggio=50000,
    **kwargs
):
    return RifornimentoCreate(
        data_ora=(
            data_ora
            if data_ora is not None
            else datetime(2026, 12, 18, 10, 0)
        ),
        tipo_alimentazione=alimentazione_id,
        importo_totale=Decimal(importo),
        quantita=(
            Decimal(quantita)
            if quantita is not None
            else None
        ),
        chilometraggio=chilometraggio,
        completamento="COMPLETO",
        **kwargs,
    )


def verifica_errore_http(funzione, status_code):
    with pytest.raises(HTTPException) as errore:
        funzione()

    assert errore.value.status_code == status_code


# --------------------------------------------------
# ACCESSO AI VEICOLI
# --------------------------------------------------

def test_accesso_proprietario(db):
    proprietario, veicolo, _ = crea_dati_base(db)

    risultato = rifornimento_service.verifica_accesso_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
    )

    assert risultato.id_veicolo == veicolo.id_veicolo


def test_accesso_collaboratore_attivo(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    risultato = rifornimento_service.verifica_accesso_veicolo(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
    )

    assert risultato.id_veicolo == veicolo.id_veicolo


@pytest.mark.parametrize(
    "stato",
    ["IN_ATTESA", "REVOCATA"],
)
def test_accesso_negato_condivisione_non_attiva(db, stato):
    proprietario, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo, stato)

    verifica_errore_http(
        lambda: rifornimento_service.verifica_accesso_veicolo(
            db,
            veicolo.id_veicolo,
            collaboratore.id_utente,
        ),
        404,
    )


def test_accesso_negato_senza_condivisione(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")

    verifica_errore_http(
        lambda: rifornimento_service.verifica_accesso_veicolo(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente,
        ),
        404,
    )


def test_accesso_veicolo_inesistente(db):
    utente = crea_utente(db)

    verifica_errore_http(
        lambda: rifornimento_service.verifica_accesso_veicolo(
            db,
            999,
            utente.id_utente,
        ),
        404,
    )


# --------------------------------------------------
# VERIFICA ALIMENTAZIONE
# --------------------------------------------------

def test_verifica_alimentazione_esistente_e_associata(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    risultato = rifornimento_service.verifica_alimentazione(
        db,
        veicolo.id_veicolo,
        benzina.id_alimentazione,
    )

    assert risultato.id_alimentazione == benzina.id_alimentazione


def test_verifica_alimentazione_inesistente(db):
    _, veicolo, _ = crea_dati_base(db)

    verifica_errore_http(
        lambda: rifornimento_service.verifica_alimentazione(
            db,
            veicolo.id_veicolo,
            999,
        ),
        404,
    )


def test_verifica_alimentazione_non_associata(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    diesel = crea_alimentazione(db, "Diesel", "L")

    verifica_errore_http(
        lambda: rifornimento_service.verifica_alimentazione(
            db,
            veicolo.id_veicolo,
            diesel.id_alimentazione,
        ),
        400,
    )


# --------------------------------------------------
# LETTURA RIFORNIMENTI
# --------------------------------------------------

def test_proprietario_visualizza_rifornimenti(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    crea_rifornimento(db, veicolo, proprietario, benzina)
    crea_rifornimento(db, veicolo, proprietario, benzina)

    risultati = rifornimento_service.get_rifornimenti_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
    )

    assert len(risultati) == 2


def test_collaboratore_visualizza_rifornimenti(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    crea_rifornimento(db, veicolo, proprietario, benzina)

    risultati = rifornimento_service.get_rifornimenti_veicolo(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
    )

    assert len(risultati) == 1


def test_utente_senza_accesso_non_visualizza_rifornimenti(db):
    _, veicolo, _ = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")

    verifica_errore_http(
        lambda: rifornimento_service.get_rifornimenti_veicolo(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente,
        ),
        404,
    )


# --------------------------------------------------
# CALCOLO PREZZO UNITARIO
# --------------------------------------------------

def test_calcola_prezzo_unitario(db):
    risultato = rifornimento_service.calcola_prezzo_unitario(
        Decimal("40.00"),
        Decimal("10.000"),
    )

    assert risultato == Decimal("4.0000")


def test_calcola_prezzo_unitario_con_quantita_zero(db):
    verifica_errore_http(
        lambda: rifornimento_service.calcola_prezzo_unitario(
            Decimal("40.00"),
            Decimal("0"),
        ),
        422,
    )

def test_calcola_prezzo_unitario_rifiuta_valore_superiore_al_limite(db):
    verifica_errore_http(
        lambda: rifornimento_service.calcola_prezzo_unitario(
            Decimal("1000000000.00"),
            Decimal("1.000"),
        ),
        422,
    )


def test_calcola_prezzo_unitario_accetta_valore_al_limite_inferiore(db):
    risultato = rifornimento_service.calcola_prezzo_unitario(
        Decimal("99999999.99"),
        Decimal("1.000"),
    )

    assert risultato == Decimal("99999999.9900")


def test_verifica_limite_decimal_rifiuta_valore_al_limite(db):
    verifica_errore_http(
        lambda: rifornimento_service.verifica_limite_decimal(
            Decimal("100000000"),
            Decimal("100000000"),
            "prezzo unitario",
        ),
        422,
    )


def test_verifica_limite_decimal_accetta_valore_inferiore(db):
    risultato = rifornimento_service.verifica_limite_decimal(
        Decimal("99999999.9999"),
        Decimal("100000000"),
        "prezzo unitario",
    )

    assert risultato == Decimal("99999999.9999")

def test_verifica_limite_importo_totale_rifiuta_valore_al_limite(db):
    verifica_errore_http(
        lambda: rifornimento_service.verifica_limite_decimal(
            Decimal("10000000000"),
            Decimal("10000000000"),
            "importo totale",
        ),
        422,
    )


def test_verifica_limite_importo_totale_accetta_valore_massimo(db):
    risultato = rifornimento_service.verifica_limite_decimal(
        Decimal("9999999999.99"),
        Decimal("10000000000"),
        "importo totale",
    )

    assert risultato == Decimal("9999999999.99")


# --------------------------------------------------
# CREAZIONE RIFORNIMENTI
# --------------------------------------------------

def test_proprietario_crea_rifornimento(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    dati = crea_dati_richiesta(
        benzina.id_alimentazione,
    )

    risultato = rifornimento_service.crea_rifornimento(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati,
    )

    assert risultato.id_rifornimento is not None
    assert risultato.veicolo_id == veicolo.id_veicolo
    assert risultato.created_by == proprietario.id_utente
    assert risultato.importo_totale == Decimal("40.00")
    assert risultato.quantita == Decimal("10.000")
    assert risultato.prezzo_unitario == Decimal("4.0000")
    assert risultato.unita_misura == "L"


def test_collaboratore_crea_rifornimento(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    dati = crea_dati_richiesta(
        benzina.id_alimentazione,
    )

    risultato = rifornimento_service.crea_rifornimento(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        dati,
    )

    assert risultato.created_by == collaboratore.id_utente


def test_utente_senza_accesso_non_crea_rifornimento(db):
    _, veicolo, benzina = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")

    dati = crea_dati_richiesta(benzina.id_alimentazione)

    verifica_errore_http(
        lambda: rifornimento_service.crea_rifornimento(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente,
            dati,
        ),
        404,
    )


def test_creazione_rifornimento_senza_quantita_non_elettrica_negata(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    dati = crea_dati_richiesta(
        benzina.id_alimentazione,
        quantita=None,
    )

    verifica_errore_http(
        lambda: rifornimento_service.crea_rifornimento(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


def test_creazione_rifornimento_non_elettrico_con_tipo_ricarica_negata(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    dati = crea_dati_richiesta(
        benzina.id_alimentazione,
        tipo_ricarica="CASA",
    )

    verifica_errore_http(
        lambda: rifornimento_service.crea_rifornimento(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


def test_creazione_rifornimento_elettrico_senza_quantita(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    elettricita = crea_dati_elettrici(db, veicolo)

    dati = crea_dati_richiesta(
        elettricita.id_alimentazione,
        importo="20.00",
        quantita=None,
        tipo_ricarica="CASA",
    )

    risultato = rifornimento_service.crea_rifornimento(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati,
    )

    assert risultato.quantita is None
    assert risultato.prezzo_unitario is None
    assert risultato.unita_misura == "kWh"
    assert risultato.tipo_ricarica == "CASA"


def test_creazione_rifornimento_quantita_zero_negata(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    dati = crea_dati_richiesta(
        benzina.id_alimentazione,
        quantita="0",
    )

    verifica_errore_http(
        lambda: rifornimento_service.crea_rifornimento(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


def test_rollback_creazione_rifornimento(db, monkeypatch):
    proprietario, veicolo, benzina = crea_dati_base(db)

    dati = crea_dati_richiesta(benzina.id_alimentazione)

    def errore_create(db, rifornimento):
        db.add(rifornimento)
        db.flush()
        raise RuntimeError("Errore simulato")

    monkeypatch.setattr(
        rifornimento_service.rifornimento_repository,
        "create",
        errore_create,
    )

    with pytest.raises(RuntimeError):
        rifornimento_service.crea_rifornimento(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati,
        )

    risultati = rifornimento_service.rifornimento_repository.get_by_veicolo(
        db,
        veicolo.id_veicolo,
    )

    assert risultati == []

def test_creazione_rifornimento_chilometraggio_inferiore_al_precedente(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
        data_ora=datetime(2026, 12, 17, 10, 0),
        chilometraggio=50000,
    )

    dati = crea_dati_richiesta(
        benzina.id_alimentazione,
        chilometraggio=49000,
    )

    verifica_errore_http(
        lambda: rifornimento_service.crea_rifornimento(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati,
        ),
        422,
    )

def test_creazione_rifornimento_chilometraggio_superiore_al_successivo(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
        data_ora=datetime(2026, 12, 19, 10, 0),
        chilometraggio=51000,
    )

    dati = crea_dati_richiesta(
        benzina.id_alimentazione,
        chilometraggio=52000,
    )

    verifica_errore_http(
        lambda: rifornimento_service.crea_rifornimento(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


# --------------------------------------------------
# MODIFICA RIFORNIMENTI
# --------------------------------------------------

def test_proprietario_modifica_rifornimento(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        importo_totale=Decimal("50.00"),
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.importo_totale == Decimal("50.00")


def test_collaboratore_modifica_proprio_rifornimento(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        collaboratore,
        benzina,
    )

    dati = RifornimentoUpdate(
        chilometraggio=51000,
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        collaboratore.id_utente,
        dati,
    )

    assert risultato.chilometraggio == 51000


def test_collaboratore_non_modifica_rifornimento_altrui(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        chilometraggio=51000,
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            collaboratore.id_utente,
            dati,
        ),
        403,
    )


def test_utente_senza_accesso_non_modifica_rifornimento(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        chilometraggio=51000,
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            altro_utente.id_utente,
            dati,
        ),
        404,
    )


def test_modifica_rifornimento_inesistente(db):
    proprietario, veicolo, _ = crea_dati_base(db)

    dati = RifornimentoUpdate(
        chilometraggio=51000,
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            999,
            proprietario.id_utente,
            dati,
        ),
        404,
    )


def test_non_si_puo_modificare_rifornimento_di_altro_veicolo(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    altro_veicolo = crea_veicolo(
        db,
        proprietario,
        "Seconda auto",
    )
    associa_alimentazione(db, altro_veicolo, benzina)

    rifornimento = crea_rifornimento(
        db,
        altro_veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        chilometraggio=51000,
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            proprietario.id_utente,
            dati,
        ),
        404,
    )

def test_modifica_rifornimento_chilometraggio_inferiore_al_precedente(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
        data_ora=datetime(2026, 12, 16, 10, 0),
        chilometraggio=50000,
    )

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
        data_ora=datetime(2026, 12, 17, 10, 0),
        chilometraggio=51000,
    )

    dati = RifornimentoUpdate(chilometraggio=49000)

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


# --------------------------------------------------
# TRASFERIMENTO TRA VEICOLI
# --------------------------------------------------

def test_proprietario_trasferisce_rifornimento(db):
    proprietario, veicolo_origine, benzina = crea_dati_base(db)

    veicolo_destinazione = crea_veicolo(
        db,
        proprietario,
        "Seconda auto",
    )
    associa_alimentazione(db, veicolo_destinazione, benzina)

    rifornimento = crea_rifornimento(
        db,
        veicolo_origine,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        veicolo_id=veicolo_destinazione.id_veicolo,
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo_origine.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.veicolo_id == veicolo_destinazione.id_veicolo
    assert risultato.created_by == proprietario.id_utente


def test_collaboratore_trasferisce_proprio_rifornimento_con_accesso_a_entrambi(
    db,
):
    proprietario, veicolo_origine, benzina = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    veicolo_destinazione = crea_veicolo(
        db,
        proprietario,
        "Seconda auto",
    )
    associa_alimentazione(db, veicolo_destinazione, benzina)

    crea_condivisione(db, collaboratore, veicolo_origine)
    crea_condivisione(db, collaboratore, veicolo_destinazione)

    rifornimento = crea_rifornimento(
        db,
        veicolo_origine,
        collaboratore,
        benzina,
    )

    dati = RifornimentoUpdate(
        veicolo_id=veicolo_destinazione.id_veicolo,
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo_origine.id_veicolo,
        rifornimento.id_rifornimento,
        collaboratore.id_utente,
        dati,
    )

    assert risultato.veicolo_id == veicolo_destinazione.id_veicolo


def test_collaboratore_non_trasferisce_senza_accesso_destinazione(db):
    proprietario, veicolo_origine, benzina = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    veicolo_destinazione = crea_veicolo(
        db,
        proprietario,
        "Seconda auto",
    )
    associa_alimentazione(db, veicolo_destinazione, benzina)

    crea_condivisione(db, collaboratore, veicolo_origine)

    rifornimento = crea_rifornimento(
        db,
        veicolo_origine,
        collaboratore,
        benzina,
    )

    db.commit()

    dati = RifornimentoUpdate(
        veicolo_id=veicolo_destinazione.id_veicolo,
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo_origine.id_veicolo,
            rifornimento.id_rifornimento,
            collaboratore.id_utente,
            dati,
        ),
        404,
    )

    rifornimento_verificato = (
        rifornimento_service.rifornimento_repository.get_by_id(
            db,
            rifornimento.id_rifornimento,
        )
    )

    assert rifornimento_verificato is not None
    assert rifornimento_verificato.veicolo_id == veicolo_origine.id_veicolo


def test_trasferimento_con_alimentazione_non_associata_negato(db):
    proprietario, veicolo_origine, benzina = crea_dati_base(db)

    veicolo_destinazione = crea_veicolo(
        db,
        proprietario,
        "Seconda auto",
    )

    rifornimento = crea_rifornimento(
        db,
        veicolo_origine,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        veicolo_id=veicolo_destinazione.id_veicolo,
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo_origine.id_veicolo,
            rifornimento.id_rifornimento,
            proprietario.id_utente,
            dati,
        ),
        400,
    )

def test_trasferimento_rifornimento_con_chilometraggio_incompatibile(db):
    proprietario, veicolo_origine, benzina = crea_dati_base(db)

    veicolo_destinazione = crea_veicolo(
        db,
        proprietario,
        "Seconda auto",
    )
    associa_alimentazione(db, veicolo_destinazione, benzina)

    rifornimento = crea_rifornimento(
        db,
        veicolo_origine,
        proprietario,
        benzina,
        data_ora=datetime(2026, 12, 17, 10, 0),
        chilometraggio=50000,
    )

    crea_rifornimento(
        db,
        veicolo_destinazione,
        proprietario,
        benzina,
        data_ora=datetime(2026, 12, 18, 10, 0),
        chilometraggio=49000,
    )

    db.commit()

    dati = RifornimentoUpdate(
        veicolo_id=veicolo_destinazione.id_veicolo,
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo_origine.id_veicolo,
            rifornimento.id_rifornimento,
            proprietario.id_utente,
            dati,
        ),
        422,
    )

    db.expire_all()

    risultato = rifornimento_service.rifornimento_repository.get_by_id(
        db,
        rifornimento.id_rifornimento,
    )

    assert risultato is not None
    assert risultato.veicolo_id == veicolo_origine.id_veicolo


# --------------------------------------------------
# ALIMENTAZIONE E TIPO DI RICARICA IN MODIFICA
# --------------------------------------------------

def test_modifica_alimentazione_aggiorna_unita_misura(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    elettricita = crea_dati_elettrici(db, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        tipo_alimentazione=elettricita.id_alimentazione,
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.tipo_alimentazione == elettricita.id_alimentazione
    assert risultato.unita_misura == "kWh"


def test_modifica_alimentazione_non_elettrica_richiede_quantita(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    elettricita = crea_dati_elettrici(db, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        elettricita,
        quantita=None,
        prezzo=None,
        tipo_ricarica="CASA",
    )

    dati = RifornimentoUpdate(
        tipo_alimentazione=benzina.id_alimentazione,
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


def test_passaggio_a_non_elettrico_azzera_tipo_ricarica(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    elettricita = crea_dati_elettrici(db, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        elettricita,
        quantita="10.000",
        prezzo="4.0000",
        tipo_ricarica="CASA",
    )

    dati = RifornimentoUpdate(
        tipo_alimentazione=benzina.id_alimentazione,
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.tipo_ricarica is None
    assert risultato.unita_misura == "L"


def test_tipo_ricarica_non_elettrico_in_modifica_negato(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        tipo_ricarica="CASA",
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


# --------------------------------------------------
# RICALCOLI ECONOMICI
# --------------------------------------------------

def test_modifica_importo_e_quantita_ricalcola_prezzo(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        importo_totale=Decimal("60.00"),
        quantita=Decimal("12.000"),
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.importo_totale == Decimal("60.00")
    assert risultato.quantita == Decimal("12.000")
    assert risultato.prezzo_unitario == Decimal("5.0000")


def test_modifica_prezzo_e_quantita_ricalcola_importo(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        prezzo_unitario=Decimal("5.0000"),
        quantita=Decimal("12.000"),
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.prezzo_unitario == Decimal("5.0000")
    assert risultato.quantita == Decimal("12.000")
    assert risultato.importo_totale == Decimal("60.00")


def test_modifica_tutti_i_valori_importo_e_quantita_prevalgono(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        importo_totale=Decimal("60.00"),
        quantita=Decimal("12.000"),
        prezzo_unitario=Decimal("9.0000"),
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.importo_totale == Decimal("60.00")
    assert risultato.quantita == Decimal("12.000")
    assert risultato.prezzo_unitario == Decimal("5.0000")


def test_modifica_solo_importo_non_ricalcola_altri_valori(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        importo_totale=Decimal("50.00"),
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.importo_totale == Decimal("50.00")
    assert risultato.quantita == Decimal("10.000")
    assert risultato.prezzo_unitario == Decimal("4.0000")


def test_modifica_solo_quantita_non_ricalcola_altri_valori(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        quantita=Decimal("12.000"),
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.importo_totale == Decimal("40.00")
    assert risultato.quantita == Decimal("12.000")
    assert risultato.prezzo_unitario == Decimal("4.0000")


def test_modifica_importo_e_quantita_zero_negata(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        importo_totale=Decimal("40.00"),
        quantita=Decimal("0"),
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


def test_modifica_prezzo_e_quantita_zero_negata(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    dati = RifornimentoUpdate(
        prezzo_unitario=Decimal("5.0000"),
        quantita=Decimal("0"),
    )

    verifica_errore_http(
        lambda: rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


def test_modifica_quantita_null_su_elettrico_non_ricalcola(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    elettricita = crea_dati_elettrici(db, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        elettricita,
        quantita="10.000",
        prezzo="4.0000",
        tipo_ricarica="CASA",
    )

    dati = RifornimentoUpdate(
        quantita=None,
        importo_totale=Decimal("50.00"),
    )

    risultato = rifornimento_service.modifica_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        proprietario.id_utente,
        dati,
    )

    assert risultato.importo_totale == Decimal("50.00")
    assert risultato.quantita is None
    assert risultato.prezzo_unitario == Decimal("4.0000")


# --------------------------------------------------
# ELIMINAZIONE RIFORNIMENTI
# --------------------------------------------------

def test_proprietario_elimina_rifornimento(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )
    rifornimento_id = rifornimento.id_rifornimento

    risultato = rifornimento_service.elimina_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento_id,
        proprietario.id_utente,
    )

    assert risultato is None

    assert (
        rifornimento_service.rifornimento_repository.get_by_id(
            db,
            rifornimento_id,
        )
        is None
    )


def test_collaboratore_elimina_proprio_rifornimento(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        collaboratore,
        benzina,
    )

    risultato = rifornimento_service.elimina_rifornimento(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento,
        collaboratore.id_utente,
    )

    assert risultato is None

    assert (
        rifornimento_service.rifornimento_repository.get_by_id(
            db,
            rifornimento.id_rifornimento,
        )
        is None
    )


def test_utente_senza_accesso_non_elimina_rifornimento(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    verifica_errore_http(
        lambda: rifornimento_service.elimina_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            altro_utente.id_utente,
        ),
        404,
    )


def test_eliminazione_rifornimento_inesistente(db):
    proprietario, veicolo, _ = crea_dati_base(db)

    verifica_errore_http(
        lambda: rifornimento_service.elimina_rifornimento(
            db,
            veicolo.id_veicolo,
            999,
            proprietario.id_utente,
        ),
        404,
    )


def test_non_si_puo_eliminare_rifornimento_di_altro_veicolo(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    altro_veicolo = crea_veicolo(
        db,
        proprietario,
        "Seconda auto",
    )
    associa_alimentazione(db, altro_veicolo, benzina)

    rifornimento = crea_rifornimento(
        db,
        altro_veicolo,
        proprietario,
        benzina,
    )

    verifica_errore_http(
        lambda: rifornimento_service.elimina_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento.id_rifornimento,
            proprietario.id_utente,
        ),
        404,
    )


def test_rollback_eliminazione_rifornimento(db, monkeypatch):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )
    rifornimento_id = rifornimento.id_rifornimento

    db.commit()

    def errore_delete(db, rifornimento):
        db.delete(rifornimento)
        db.flush()
        raise RuntimeError("Errore simulato")

    monkeypatch.setattr(
        rifornimento_service.rifornimento_repository,
        "delete",
        errore_delete,
    )

    with pytest.raises(RuntimeError):
        rifornimento_service.elimina_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento_id,
            proprietario.id_utente,
        )

    risultato = (
        rifornimento_service.rifornimento_repository.get_by_id(
            db,
            rifornimento_id,
        )
    )

    assert risultato is not None


def test_rollback_modifica_rifornimento(db, monkeypatch):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
        importo="40.00",
    )
    rifornimento_id = rifornimento.id_rifornimento

    db.commit()

    def errore_update(db, rifornimento, dati):
        for campo, valore in dati.items():
            setattr(rifornimento, campo, valore)

        db.flush()
        raise RuntimeError("Errore simulato")

    monkeypatch.setattr(
        rifornimento_service.rifornimento_repository,
        "update",
        errore_update,
    )

    dati = RifornimentoUpdate(
        importo_totale=Decimal("60.00"),
    )

    with pytest.raises(RuntimeError):
        rifornimento_service.modifica_rifornimento(
            db,
            veicolo.id_veicolo,
            rifornimento_id,
            proprietario.id_utente,
            dati,
        )

    risultato = (
        rifornimento_service.rifornimento_repository.get_by_id(
            db,
            rifornimento_id,
        )
    )

    assert risultato.importo_totale == Decimal("40.00")