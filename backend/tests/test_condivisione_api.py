from datetime import datetime, timedelta

import pytest

from app.core.security import create_access_token
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.services import condivisione_service


# --------------------------------------------------
# CONFIGURAZIONE TEST
# --------------------------------------------------

DATA_TEST = datetime(2026, 12, 21, 10, 0, 0)


@pytest.fixture
def orologio(monkeypatch):
    monkeypatch.setattr(
        condivisione_service,
        "_utc_now",
        lambda: DATA_TEST
    )
    return DATA_TEST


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
        stato="ATTIVA",
        data_invito=None,
        data_inizio=None,
        data_fine=None
):
    if data_invito is None:
        data_invito = DATA_TEST - timedelta(days=1)

    if data_inizio is None and stato == "ATTIVA":
        data_inizio = DATA_TEST - timedelta(days=1)

    condivisione = Condivisione(
        utente_id=utente.id_utente,
        veicolo_id=veicolo.id_veicolo,
        ruolo="COLLABORATORE",
        stato=stato,
        data_invito=data_invito,
        data_inizio=data_inizio,
        data_fine=data_fine,
    )

    db.add(condivisione)
    db.flush()

    return condivisione


def headers(utente):
    token = create_access_token(utente.id_utente)
    return {"Authorization": f"Bearer {token}"}


def dati_invito(email):
    return {"email": email}


# --------------------------------------------------
# AUTENTICAZIONE
# --------------------------------------------------

def test_elenco_condivisioni_veicolo_senza_autenticazione(client):
    response = client.get(
        "/api/veicoli/1/condivisioni"
    )
    assert response.status_code == 401


def test_invita_utente_senza_autenticazione(client):
    response = client.post(
        "/api/veicoli/1/condivisioni",
        json=dati_invito("destinatario@example.com"),
    )
    assert response.status_code == 401


def test_condivisioni_ricevute_senza_autenticazione(client):
    response = client.get("/api/condivisioni/ricevute")
    assert response.status_code == 401


def test_accetta_invito_senza_autenticazione(client):
    response = client.post(
        "/api/condivisioni/1/accetta"
    )
    assert response.status_code == 401


def test_annulla_invito_senza_autenticazione(client):
    response = client.delete(
        "/api/condivisioni/1/invito"
    )
    assert response.status_code == 401


def test_revoca_condivisione_senza_autenticazione(client):
    response = client.post(
        "/api/condivisioni/1/revoca"
    )
    assert response.status_code == 401


def test_ripristina_condivisione_senza_autenticazione(client):
    response = client.post(
        "/api/condivisioni/1/ripristina"
    )
    assert response.status_code == 401


# --------------------------------------------------
# INVIO INVITI
# --------------------------------------------------

def test_proprietario_invita_utente(client, db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "destinatario@example.com")
    veicolo = crea_veicolo(db, proprietario)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/condivisioni",
        headers=headers(proprietario),
        json=dati_invito(destinatario.email),
    )

    assert response.status_code == 201

    dati = response.json()

    assert dati["utente_id"] == destinatario.id_utente
    assert dati["veicolo_id"] == veicolo.id_veicolo
    assert dati["ruolo"] == "COLLABORATORE"
    assert dati["stato"] == "IN_ATTESA"
    assert dati["data_inizio"] is None
    assert dati["data_fine"] is None


def test_invito_a_utente_inesistente(client, db, orologio):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/condivisioni",
        headers=headers(proprietario),
        json=dati_invito("inesistente@example.com"),
    )

    assert response.status_code == 404


def test_proprietario_non_puo_invitare_se_stesso(client, db, orologio):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/condivisioni",
        headers=headers(proprietario),
        json=dati_invito(proprietario.email),
    )

    assert response.status_code == 422


def test_collaboratore_non_puo_inviare_inviti(client, db, orologio):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    destinatario = crea_utente(db, "destinatario@example.com")
    veicolo = crea_veicolo(db, proprietario)

    crea_condivisione(db, collaboratore, veicolo)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/condivisioni",
        headers=headers(collaboratore),
        json=dati_invito(destinatario.email),
    )

    assert response.status_code == 403


def test_invito_duplicato_restituisce_conflitto(client, db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "destinatario@example.com")
    veicolo = crea_veicolo(db, proprietario)

    crea_condivisione(
        db,
        destinatario,
        veicolo,
        stato="IN_ATTESA",
    )

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/condivisioni",
        headers=headers(proprietario),
        json=dati_invito(destinatario.email),
    )

    assert response.status_code == 409


# --------------------------------------------------
# ELENCHI
# --------------------------------------------------

def test_proprietario_visualizza_condivisioni_veicolo(
        client, db, orologio
):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
    )

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/condivisioni",
        headers=headers(proprietario),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id_condivisione"] == condivisione.id_condivisione


def test_collaboratore_non_visualizza_gestione_condivisioni(
        client, db, orologio
):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    crea_condivisione(db, collaboratore, veicolo)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/condivisioni",
        headers=headers(collaboratore),
    )

    assert response.status_code == 403


def test_utente_visualizza_solo_condivisioni_ricevute(
        client, db, orologio
):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "destinatario@example.com")
    altro_utente = crea_utente(db, "altro@example.com")

    veicolo = crea_veicolo(db, proprietario)
    altro_veicolo = crea_veicolo(db, altro_utente)

    condivisione = crea_condivisione(
        db,
        destinatario,
        veicolo,
    )

    crea_condivisione(
        db,
        altro_utente,
        altro_veicolo,
    )

    response = client.get(
        "/api/condivisioni/ricevute",
        headers=headers(destinatario),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id_condivisione"] == condivisione.id_condivisione


# --------------------------------------------------
# ACCETTAZIONE INVITI
# --------------------------------------------------

def test_destinatario_accetta_invito(client, db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "destinatario@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        destinatario,
        veicolo,
        stato="IN_ATTESA",
    )

    response = client.post(
        f"/api/condivisioni/{condivisione.id_condivisione}/accetta",
        headers=headers(destinatario),
    )

    assert response.status_code == 200
    assert response.json()["stato"] == "ATTIVA"
    assert response.json()["data_inizio"] is not None
    assert response.json()["data_fine"] is None


def test_altro_utente_non_puo_accettare_invito(client, db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "destinatario@example.com")
    altro_utente = crea_utente(db, "altro@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        destinatario,
        veicolo,
        stato="IN_ATTESA",
    )

    response = client.post(
        f"/api/condivisioni/{condivisione.id_condivisione}/accetta",
        headers=headers(altro_utente),
    )

    assert response.status_code == 404


def test_invito_scaduto_non_puo_essere_accettato(client, db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "destinatario@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        destinatario,
        veicolo,
        stato="IN_ATTESA",
        data_invito=DATA_TEST - timedelta(days=30),
    )

    condivisione_id = condivisione.id_condivisione

    response = client.post(
        f"/api/condivisioni/{condivisione_id}/accetta",
        headers=headers(destinatario),
    )

    assert response.status_code == 404
    assert db.get(Condivisione, condivisione_id) is None


# --------------------------------------------------
# ANNULLAMENTO INVITI
# --------------------------------------------------

def test_proprietario_annulla_invito(client, db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "destinatario@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        destinatario,
        veicolo,
        stato="IN_ATTESA",
    )

    condivisione_id = condivisione.id_condivisione

    response = client.delete(
        f"/api/condivisioni/{condivisione_id}/invito",
        headers=headers(proprietario),
    )

    assert response.status_code == 204
    assert db.get(Condivisione, condivisione_id) is None


def test_collaboratore_non_puo_annullare_invito(client, db, orologio):
    proprietario = crea_utente(db)
    destinatario = crea_utente(db, "destinatario@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        destinatario,
        veicolo,
        stato="IN_ATTESA",
    )

    response = client.delete(
        f"/api/condivisioni/{condivisione.id_condivisione}/invito",
        headers=headers(destinatario),
    )

    assert response.status_code == 403


# --------------------------------------------------
# REVOCA
# --------------------------------------------------

def test_proprietario_revoca_condivisione(client, db, orologio):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
    )

    response = client.post(
        f"/api/condivisioni/{condivisione.id_condivisione}/revoca",
        headers=headers(proprietario),
    )

    assert response.status_code == 200
    assert response.json()["stato"] == "REVOCATA"
    assert response.json()["data_fine"] is not None


def test_collaboratore_non_puo_revocare_condivisione(
        client, db, orologio
):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
    )

    response = client.post(
        f"/api/condivisioni/{condivisione.id_condivisione}/revoca",
        headers=headers(collaboratore),
    )

    assert response.status_code == 403


# --------------------------------------------------
# RIPRISTINO
# --------------------------------------------------

def test_proprietario_ripristina_condivisione(
        client, db, orologio
):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="REVOCATA",
        data_fine=DATA_TEST - timedelta(days=10),
    )

    data_invito_originale = condivisione.data_invito

    response = client.post(
        f"/api/condivisioni/{condivisione.id_condivisione}/ripristina",
        headers=headers(proprietario),
    )

    assert response.status_code == 200

    dati = response.json()

    assert dati["stato"] == "ATTIVA"
    assert dati["data_fine"] is None
    assert dati["data_inizio"] is not None
    assert datetime.fromisoformat(dati["data_invito"]) == data_invito_originale


def test_collaboratore_non_puo_ripristinare_condivisione(
        client, db, orologio
):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="REVOCATA",
        data_fine=DATA_TEST - timedelta(days=10),
    )

    response = client.post(
        f"/api/condivisioni/{condivisione.id_condivisione}/ripristina",
        headers=headers(collaboratore),
    )

    assert response.status_code == 403


def test_non_si_puo_ripristinare_condivisione_scaduta(
        client, db, orologio
):
    proprietario = crea_utente(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    veicolo = crea_veicolo(db, proprietario)

    condivisione = crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="REVOCATA",
        data_fine=DATA_TEST - timedelta(days=31),
    )

    condivisione_id = condivisione.id_condivisione

    response = client.post(
        f"/api/condivisioni/{condivisione_id}/ripristina",
        headers=headers(proprietario),
    )

    assert response.status_code == 404
    assert db.get(Condivisione, condivisione_id) is None