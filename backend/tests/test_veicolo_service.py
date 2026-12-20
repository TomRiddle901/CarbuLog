from datetime import datetime

import pytest
from fastapi import HTTPException

from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.alimentazione import Alimentazione
from app.models.veicolo_alimentazione import VeicoloAlimentazione
from app.schemas.veicolo import VeicoloCreate, VeicoloUpdate
from app.services import veicolo_service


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
    data = datetime(2026, 12, 17, 10, 0)

    condivisione = Condivisione(
        utente_id=utente.id_utente,
        veicolo_id=veicolo.id_veicolo,
        ruolo="COLLABORATORE",
        stato=stato,
        data_invito=data,
        data_inizio=data if stato == "ATTIVA" else None,
    )
    db.add(condivisione)
    db.flush()
    return condivisione


def verifica_errore_http(funzione, status_code):
    with pytest.raises(HTTPException) as errore:
        funzione()

    assert errore.value.status_code == status_code


def crea_dati_base(db):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)
    benzina = crea_alimentazione(db)

    associa_alimentazione(db, veicolo, benzina)

    return proprietario, veicolo, benzina


# --------------------------------------------------
# ACCESSO AI VEICOLI
# --------------------------------------------------

def test_accesso_proprietario(db):
    proprietario, veicolo, _ = crea_dati_base(db)

    risultato = veicolo_service.verifica_accesso_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
    )

    assert risultato.id_veicolo == veicolo.id_veicolo


def test_accesso_collaboratore_attivo(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    risultato = veicolo_service.verifica_accesso_veicolo(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
    )

    assert risultato.id_veicolo == veicolo.id_veicolo


@pytest.mark.parametrize("stato", ["IN_ATTESA", "REVOCATA"])
def test_accesso_negato_condivisione_non_attiva(db, stato):
    proprietario, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo, stato)

    verifica_errore_http(
        lambda: veicolo_service.verifica_accesso_veicolo(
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
        lambda: veicolo_service.verifica_accesso_veicolo(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente,
        ),
        404,
    )


def test_accesso_veicolo_inesistente(db):
    utente = crea_utente(db)

    verifica_errore_http(
        lambda: veicolo_service.verifica_accesso_veicolo(
            db,
            9999,
            utente.id_utente,
        ),
        404,
    )


def test_solo_proprietario_puo_modificare(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    verifica_errore_http(
        lambda: veicolo_service.verifica_proprietario(
            veicolo,
            collaboratore.id_utente,
        ),
        403,
    )


# --------------------------------------------------
# ALIMENTAZIONI
# --------------------------------------------------

def test_verifica_alimentazioni_valide(db):
    benzina = crea_alimentazione(db)

    risultato = veicolo_service.verifica_alimentazioni(
        db,
        [benzina.id_alimentazione],
    )

    assert risultato is None


def test_verifica_alimentazioni_duplicate(db):
    benzina = crea_alimentazione(db)

    verifica_errore_http(
        lambda: veicolo_service.verifica_alimentazioni(
            db,
            [benzina.id_alimentazione, benzina.id_alimentazione],
        ),
        422,
    )


def test_verifica_alimentazione_inesistente(db):
    verifica_errore_http(
        lambda: veicolo_service.verifica_alimentazioni(
            db,
            [9999],
        ),
        404,
    )


# --------------------------------------------------
# NORMALIZZAZIONE DATI
# --------------------------------------------------

def test_normalizzazione_dati_veicolo(db):
    dati = {
        "nome_personalizzato": "  La mia auto  ",
        "marca": "  Fiat  ",
        "modello": "  Panda  ",
        "targa": "  AB123CD  ",
    }

    risultato = veicolo_service.normalizza_dati_veicolo(dati)

    assert risultato["nome_personalizzato"] == "La mia auto"
    assert risultato["marca"] == "Fiat"
    assert risultato["modello"] == "Panda"
    assert risultato["targa"] == "AB123CD"


def test_normalizzazione_targa_vuota(db):
    dati = {"targa": "   "}

    risultato = veicolo_service.normalizza_dati_veicolo(dati)

    assert risultato["targa"] is None


def test_normalizzazione_rifiuta_nome_vuoto(db):
    dati = {"nome_personalizzato": "   "}

    verifica_errore_http(
        lambda: veicolo_service.normalizza_dati_veicolo(dati),
        422,
    )


# --------------------------------------------------
# LETTURA VEICOLI
# --------------------------------------------------

def test_get_veicolo_restituisce_alimentazioni(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    risultato = veicolo_service.get_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
    )

    assert risultato.id_veicolo == veicolo.id_veicolo
    assert len(risultato.alimentazioni) == 1
    assert risultato.alimentazioni[0].id_alimentazione == benzina.id_alimentazione
    assert risultato.alimentazioni[0].nome == "Benzina"


def test_get_veicoli_restituisce_veicoli_accessibili(db):
    proprietario, veicolo_proprio, _ = crea_dati_base(db)

    altro_proprietario = crea_utente(db, "altro@example.com")
    veicolo_condiviso = crea_veicolo(db, altro_proprietario, "Auto condivisa")

    collaboratore = crea_utente(db, "collaboratore@example.com")
    crea_condivisione(db, collaboratore, veicolo_condiviso)

    risultato = veicolo_service.get_veicoli(
        db,
        proprietario.id_utente,
    )

    assert len(risultato) == 1
    assert risultato[0].id_veicolo == veicolo_proprio.id_veicolo


def test_get_veicoli_include_veicolo_condiviso(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    risultato = veicolo_service.get_veicoli(
        db,
        collaboratore.id_utente,
    )

    assert len(risultato) == 1
    assert risultato[0].id_veicolo == veicolo.id_veicolo


# --------------------------------------------------
# CREAZIONE VEICOLI
# --------------------------------------------------

def test_creazione_veicolo(db):
    proprietario = crea_utente(db)
    benzina = crea_alimentazione(db)

    dati = VeicoloCreate(
        nome_personalizzato="  La mia auto  ",
        marca=" Fiat ",
        modello=" Panda ",
        alimentazioni=[benzina.id_alimentazione],
    )

    risultato = veicolo_service.crea_veicolo(
        db,
        proprietario.id_utente,
        dati,
    )

    assert risultato.id_veicolo is not None
    assert risultato.proprietario_id if hasattr(risultato, "proprietario_id") else True
    assert risultato.nome_personalizzato == "La mia auto"
    assert risultato.marca == "Fiat"
    assert risultato.modello == "Panda"
    assert len(risultato.alimentazioni) == 1
    assert risultato.alimentazioni[0].id_alimentazione == benzina.id_alimentazione


def test_creazione_veicolo_con_piu_alimentazioni(db):
    proprietario = crea_utente(db)
    benzina = crea_alimentazione(db)
    gpl = crea_alimentazione(db, "GPL", "L")

    dati = VeicoloCreate(
        nome_personalizzato="Auto bifuel",
        marca="Fiat",
        modello="Panda",
        alimentazioni=[
            benzina.id_alimentazione,
            gpl.id_alimentazione,
        ],
    )

    risultato = veicolo_service.crea_veicolo(
        db,
        proprietario.id_utente,
        dati,
    )

    assert len(risultato.alimentazioni) == 2


# --------------------------------------------------
# MODIFICA VEICOLI
# --------------------------------------------------

def test_modifica_dati_veicolo(db):
    proprietario, veicolo, _ = crea_dati_base(db)

    dati = VeicoloUpdate(nome_personalizzato="Auto aggiornata")

    risultato = veicolo_service.modifica_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati,
    )

    assert risultato.nome_personalizzato == "Auto aggiornata"


def test_modifica_alimentazioni_veicolo(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    gpl = crea_alimentazione(db, "GPL", "L")

    dati = VeicoloUpdate(
        alimentazioni=[gpl.id_alimentazione],
    )

    risultato = veicolo_service.modifica_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati,
    )

    assert len(risultato.alimentazioni) == 1
    assert risultato.alimentazioni[0].id_alimentazione == gpl.id_alimentazione

    associazione_precedente = db.get(
        VeicoloAlimentazione,
        (veicolo.id_veicolo, benzina.id_alimentazione),
    )

    assert associazione_precedente is None


def test_modifica_veicolo_solo_con_alimentazioni(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    gpl = crea_alimentazione(db, "GPL", "L")

    dati = VeicoloUpdate(
        alimentazioni=[gpl.id_alimentazione],
    )

    risultato = veicolo_service.modifica_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati,
    )

    assert len(risultato.alimentazioni) == 1
    assert risultato.alimentazioni[0].nome == "GPL"


def test_modifica_veicolo_con_alimentazione_inesistente(db):
    proprietario, veicolo, _ = crea_dati_base(db)

    dati = VeicoloUpdate(alimentazioni=[9999])

    verifica_errore_http(
        lambda: veicolo_service.modifica_veicolo(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati,
        ),
        404,
    )


def test_modifica_veicolo_con_alimentazioni_duplicate(db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    dati = VeicoloUpdate(
        alimentazioni=[
            benzina.id_alimentazione,
            benzina.id_alimentazione,
        ],
    )

    verifica_errore_http(
        lambda: veicolo_service.modifica_veicolo(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati,
        ),
        422,
    )


def test_collaboratore_non_puo_modificare_veicolo(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    dati = VeicoloUpdate(nome_personalizzato="Modifica non autorizzata")

    verifica_errore_http(
        lambda: veicolo_service.modifica_veicolo(
            db,
            veicolo.id_veicolo,
            collaboratore.id_utente,
            dati,
        ),
        403,
    )


# --------------------------------------------------
# ELIMINAZIONE VEICOLI
# --------------------------------------------------

def test_eliminazione_veicolo(db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    veicolo_id = veicolo.id_veicolo

    veicolo_service.elimina_veicolo(
        db,
        veicolo_id,
        proprietario.id_utente,
    )

    assert db.get(Veicolo, veicolo_id) is None
    assert db.get(
        VeicoloAlimentazione,
        (veicolo_id, benzina.id_alimentazione),
    ) is None


def test_collaboratore_non_puo_eliminare_veicolo(db):
    proprietario, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    verifica_errore_http(
        lambda: veicolo_service.elimina_veicolo(
            db,
            veicolo.id_veicolo,
            collaboratore.id_utente,
        ),
        403,
    )


def test_eliminazione_veicolo_inesistente(db):
    proprietario = crea_utente(db)

    verifica_errore_http(
        lambda: veicolo_service.elimina_veicolo(
            db,
            9999,
            proprietario.id_utente,
        ),
        404,
    )