from datetime import datetime, timedelta

import pytest
from fastapi import HTTPException

from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.schemas.condivisione import CondivisioneCreate
from app.services import condivisione_service


# --------------------------------------------------
# HELPER
# --------------------------------------------------

DATA_TEST = datetime(2026, 12, 21, 10, 0, 0)


def crea_utente(db, email="utente@example.com"):
    utente = Utente(
        nome="Utente test",
        email=email,
        password_hash="hash_test",
    )
    db.add(utente)
    db.flush()
    return utente


def crea_veicolo(db, proprietario):
    veicolo = Veicolo(
        proprietario_id=proprietario.id_utente,
        nome_personalizzato="Auto test",
        marca="Fiat",
        modello="Panda",
    )
    db.add(veicolo)
    db.flush()
    return veicolo


def crea_condivisione(
    db,
    utente,
    veicolo,
    stato="IN_ATTESA",
    data_invito=None,
    data_inizio=None,
    data_fine=None,
):
    condivisione = Condivisione(
        utente_id=utente.id_utente,
        veicolo_id=veicolo.id_veicolo,
        ruolo="COLLABORATORE",
        stato=stato,
        data_invito=data_invito or DATA_TEST,
        data_inizio=data_inizio,
        data_fine=data_fine,
    )
    db.add(condivisione)
    db.flush()
    return condivisione


def verifica_errore_http(funzione, status_code):
    with pytest.raises(HTTPException) as errore:
        funzione()

    assert errore.value.status_code == status_code


@pytest.fixture
def orologio(monkeypatch):
    monkeypatch.setattr(
        condivisione_service,
        "_utc_now",
        lambda: DATA_TEST,
    )


# --------------------------------------------------
# INVIO INVITI
# --------------------------------------------------

def test_invita_utente(db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    risultato = condivisione_service.invita_utente(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        CondivisioneCreate(email="collaboratore@example.com"),
    )

    assert risultato.id_condivisione is not None
    assert risultato.utente_id == destinatario.id_utente
    assert risultato.veicolo_id == veicolo.id_veicolo
    assert risultato.ruolo == "COLLABORATORE"
    assert risultato.stato == "IN_ATTESA"
    assert risultato.data_invito == DATA_TEST
    assert risultato.data_inizio is None
    assert risultato.data_fine is None


def test_invito_con_email_inesistente(db, orologio):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)

    verifica_errore_http(
        lambda: condivisione_service.invita_utente(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            CondivisioneCreate(email="inesistente@example.com"),
        ),
        404,
    )


def test_proprietario_non_puo_invitare_se_stesso(db, orologio):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)

    verifica_errore_http(
        lambda: condivisione_service.invita_utente(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            CondivisioneCreate(email=proprietario.email),
        ),
        422,
    )


def test_solo_proprietario_puo_invitare(db, orologio):
    proprietario = crea_utente(db)
    altro_utente = crea_utente(db, "altro@example.com")
    destinatario = crea_utente(db, "destinatario@example.com")
    veicolo = crea_veicolo(db, proprietario)

    verifica_errore_http(
        lambda: condivisione_service.invita_utente(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente,
            CondivisioneCreate(email=destinatario.email),
        ),
        403,
    )


def test_non_puo_creare_due_inviti_uguali(db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    crea_condivisione(db, destinatario, veicolo)

    verifica_errore_http(
        lambda: condivisione_service.invita_utente(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            CondivisioneCreate(email=destinatario.email),
        ),
        409,
    )


def test_non_puo_invitare_collaboratore_gia_attivo(db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    crea_condivisione(
        db,
        destinatario,
        veicolo,
        stato="ATTIVA",
        data_inizio=DATA_TEST,
    )

    verifica_errore_http(
        lambda: condivisione_service.invita_utente(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            CondivisioneCreate(email=destinatario.email),
        ),
        409,
    )


# --------------------------------------------------
# ACCETTAZIONE INVITI
# --------------------------------------------------

def test_accettazione_invito(db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(db, destinatario, veicolo)
    data_invito_originale = condivisione.data_invito

    risultato = condivisione_service.accetta_invito(
        db,
        condivisione.id_condivisione,
        destinatario.id_utente,
    )

    assert risultato.stato == "ATTIVA"
    assert risultato.data_inizio == DATA_TEST
    assert risultato.data_fine is None
    assert risultato.data_invito == data_invito_originale


def test_altro_utente_non_puo_accettare_invito(db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "collaboratore@example.com")
    altro_utente = crea_utente(db, "altro@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(db, destinatario, veicolo)

    verifica_errore_http(
        lambda: condivisione_service.accetta_invito(
            db,
            condivisione.id_condivisione,
            altro_utente.id_utente,
        ),
        404,
    )


def test_invito_scaduto_non_puo_essere_accettato(db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        destinatario,
        veicolo,
        data_invito=DATA_TEST - timedelta(days=30),
    )

    verifica_errore_http(
        lambda: condivisione_service.accetta_invito(
            db,
            condivisione.id_condivisione,
            destinatario.id_utente,
        ),
        404,
    )

    assert db.get(Condivisione, condivisione.id_condivisione) is None


# --------------------------------------------------
# ANNULLAMENTO INVITI
# --------------------------------------------------

def test_proprietario_puo_annullare_invito(db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(db, destinatario, veicolo)
    condivisione_id = condivisione.id_condivisione

    condivisione_service.annulla_invito(
        db,
        condivisione_id,
        proprietario.id_utente,
    )

    assert db.get(Condivisione, condivisione_id) is None


def test_destinatario_non_puo_annullare_invito(db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(db, destinatario, veicolo)

    verifica_errore_http(
        lambda: condivisione_service.annulla_invito(
            db,
            condivisione.id_condivisione,
            destinatario.id_utente,
        ),
        403,
    )


# --------------------------------------------------
# REVOCA CONDIVISIONI
# --------------------------------------------------

def test_proprietario_puo_revocare_condivisione(db, orologio):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="ATTIVA",
        data_inizio=DATA_TEST - timedelta(days=5),
    )

    risultato = condivisione_service.revoca_condivisione(
        db,
        condivisione.id_condivisione,
        proprietario.id_utente,
    )

    assert risultato.stato == "REVOCATA"
    assert risultato.data_fine == DATA_TEST


def test_collaboratore_non_puo_revocare_condivisione(db, orologio):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="ATTIVA",
        data_inizio=DATA_TEST,
    )

    verifica_errore_http(
        lambda: condivisione_service.revoca_condivisione(
            db,
            condivisione.id_condivisione,
            collaboratore.id_utente,
        ),
        403,
    )


# --------------------------------------------------
# RIPRISTINO CONDIVISIONI
# --------------------------------------------------

def test_ripristino_immediato_condivisione(db, orologio):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    data_invito_originale = DATA_TEST - timedelta(days=20)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="REVOCATA",
        data_invito=data_invito_originale,
        data_inizio=DATA_TEST - timedelta(days=10),
        data_fine=DATA_TEST - timedelta(days=5),
    )

    condivisione_id = condivisione.id_condivisione

    risultato = condivisione_service.ripristina_condivisione(
        db,
        condivisione_id,
        proprietario.id_utente,
    )

    assert risultato.id_condivisione == condivisione_id
    assert risultato.stato == "ATTIVA"
    assert risultato.data_inizio == DATA_TEST
    assert risultato.data_fine is None
    assert risultato.data_invito == data_invito_originale


def test_ripristino_scaduto_elimina_solo_condivisione(db, orologio):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="REVOCATA",
        data_inizio=DATA_TEST - timedelta(days=60),
        data_fine=DATA_TEST - timedelta(days=31),
    )

    condivisione_id = condivisione.id_condivisione

    verifica_errore_http(
        lambda: condivisione_service.ripristina_condivisione(
            db,
            condivisione_id,
            proprietario.id_utente,
        ),
        404,
    )

    assert db.get(Condivisione, condivisione_id) is None
    assert db.get(Veicolo, veicolo.id_veicolo) is not None
    assert db.get(Utente, collaboratore.id_utente) is not None


def test_non_puo_ripristinare_condivisione_attiva(db, orologio):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="ATTIVA",
        data_inizio=DATA_TEST,
    )

    verifica_errore_http(
        lambda: condivisione_service.ripristina_condivisione(
            db,
            condivisione.id_condivisione,
            proprietario.id_utente,
        ),
        409,
    )


# --------------------------------------------------
# PULIZIA SCADENZE
# --------------------------------------------------

def test_elenco_ricevute_elimina_inviti_scaduti(db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    scaduta = crea_condivisione(
        db,
        destinatario,
        veicolo,
        data_invito=DATA_TEST - timedelta(days=30),
    )

    valida = crea_condivisione(
        db,
        destinatario,
        veicolo,
        stato="ATTIVA",
        data_invito=DATA_TEST - timedelta(days=10),
        data_inizio=DATA_TEST - timedelta(days=10),
    )

    risultato = condivisione_service.get_condivisioni_ricevute(
        db,
        destinatario.id_utente,
    )

    assert len(risultato) == 1
    assert risultato[0].id_condivisione == valida.id_condivisione
    assert db.get(Condivisione, scaduta.id_condivisione) is None