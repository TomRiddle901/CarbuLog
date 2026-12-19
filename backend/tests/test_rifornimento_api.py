import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET", "chiave-segreta-esclusivamente-per-i-test")

from datetime import datetime
from decimal import Decimal

from app.core.security import create_access_token
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.alimentazione import Alimentazione
from app.models.veicolo_alimentazione import VeicoloAlimentazione
from app.models.rifornimento import Rifornimento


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


def crea_rifornimento(db, veicolo, utente, alimentazione):
    rifornimento = Rifornimento(
        veicolo_id=veicolo.id_veicolo,
        created_by=utente.id_utente,
        data_ora=datetime(2026, 12, 17, 10, 30),
        tipo_alimentazione=alimentazione.id_alimentazione,
        importo_totale=Decimal("40.00"),
        quantita=Decimal("10.000"),
        unita_misura=alimentazione.unita_predefinita,
        prezzo_unitario=Decimal("4.0000"),
        chilometraggio=50000,
        completamento="COMPLETO",
    )
    db.add(rifornimento)
    db.flush()
    return rifornimento


def headers(utente):
    token = create_access_token(utente.id_utente)

    return {
        "Authorization": f"Bearer {token}"
    }


def crea_dati_base(db):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)
    benzina = crea_alimentazione(db)
    associa_alimentazione(db, veicolo, benzina)

    return proprietario, veicolo, benzina


# --------------------------------------------------
# AUTENTICAZIONE
# --------------------------------------------------

def test_lista_rifornimenti_senza_autenticazione(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti"
    )

    assert response.status_code == 401


def test_creazione_rifornimento_senza_autenticazione(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti",
        json={
            "data_ora": "2026-12-18T10:00:00",
            "tipo_alimentazione": benzina.id_alimentazione,
            "importo_totale": "40.00",
            "quantita": "10.000",
            "chilometraggio": 51000,
            "completamento": "COMPLETO",
        },
    )

    assert response.status_code == 401


# --------------------------------------------------
# PROPRIETARIO
# --------------------------------------------------

def test_proprietario_visualizza_rifornimenti(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti",
        headers=headers(proprietario),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["veicolo_id"] == veicolo.id_veicolo


def test_proprietario_crea_rifornimento(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti",
        headers=headers(proprietario),
        json={
            "data_ora": "2026-12-18T10:00:00",
            "tipo_alimentazione": benzina.id_alimentazione,
            "importo_totale": "40.00",
            "quantita": "10.000",
            "chilometraggio": 51000,
            "completamento": "COMPLETO",
        },
    )

    assert response.status_code == 201

    dati = response.json()

    assert dati["veicolo_id"] == veicolo.id_veicolo
    assert dati["created_by"] == proprietario.id_utente
    assert Decimal(dati["importo_totale"]) == Decimal("40.00")
    assert dati["chilometraggio"] == 51000


def test_proprietario_modifica_rifornimento(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti/"
        f"{rifornimento.id_rifornimento}",
        headers=headers(proprietario),
        json={
            "note": "Rifornimento modificato"
        },
    )

    assert response.status_code == 200
    assert response.json()["note"] == "Rifornimento modificato"


def test_proprietario_elimina_rifornimento(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    rifornimento_id = rifornimento.id_rifornimento

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti/"
        f"{rifornimento_id}",
        headers=headers(proprietario),
    )

    assert response.status_code == 204

    assert db.get(Rifornimento, rifornimento_id) is None


# --------------------------------------------------
# COLLABORATORE
# --------------------------------------------------

def test_collaboratore_visualizza_rifornimenti(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    collaboratore = crea_utente(
        db,
        "collaboratore@example.com",
    )

    crea_condivisione(db, collaboratore, veicolo)

    crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti",
        headers=headers(collaboratore),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_collaboratore_crea_rifornimento(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    collaboratore = crea_utente(
        db,
        "collaboratore@example.com",
    )

    crea_condivisione(db, collaboratore, veicolo)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti",
        headers=headers(collaboratore),
        json={
            "data_ora": "2026-12-18T10:00:00",
            "tipo_alimentazione": benzina.id_alimentazione,
            "importo_totale": "30.00",
            "quantita": "7.500",
            "chilometraggio": 51000,
            "completamento": "COMPLETO",
        },
    )

    assert response.status_code == 201
    assert response.json()["created_by"] == collaboratore.id_utente


def test_collaboratore_modifica_proprio_rifornimento(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    collaboratore = crea_utente(
        db,
        "collaboratore@example.com",
    )

    crea_condivisione(db, collaboratore, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        collaboratore,
        benzina,
    )

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti/"
        f"{rifornimento.id_rifornimento}",
        headers=headers(collaboratore),
        json={
            "note": "Modificato dal collaboratore"
        },
    )

    assert response.status_code == 200
    assert response.json()["note"] == "Modificato dal collaboratore"


def test_collaboratore_non_modifica_rifornimento_altrui(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    collaboratore = crea_utente(
        db,
        "collaboratore@example.com",
    )

    crea_condivisione(db, collaboratore, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti/"
        f"{rifornimento.id_rifornimento}",
        headers=headers(collaboratore),
        json={
            "note": "Tentativo non autorizzato"
        },
    )

    assert response.status_code == 403


def test_collaboratore_non_elimina_rifornimento(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    collaboratore = crea_utente(
        db,
        "collaboratore@example.com",
    )

    crea_condivisione(db, collaboratore, veicolo)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        proprietario,
        benzina,
    )

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti/"
        f"{rifornimento.id_rifornimento}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 403


# --------------------------------------------------
# VALIDAZIONE E ACCESSO
# --------------------------------------------------

def test_utente_senza_condivisione_non_visualizza_rifornimenti(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    altro_utente = crea_utente(
        db,
        "altro@example.com",
    )

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti",
        headers=headers(altro_utente),
    )

    assert response.status_code == 404


def test_collaboratore_con_condivisione_in_attesa_non_accede(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    collaboratore = crea_utente(
        db,
        "collaboratore@example.com",
    )

    crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="IN_ATTESA",
    )

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti",
        headers=headers(collaboratore),
    )

    assert response.status_code == 404


def test_veicolo_inesistente(client, db):
    utente = crea_utente(db)

    response = client.get(
        "/api/veicoli/99999/rifornimenti",
        headers=headers(utente),
    )

    assert response.status_code == 404


def test_creazione_rifornimento_con_dati_non_validi(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/rifornimenti",
        headers=headers(proprietario),
        json={
            "data_ora": "2026-12-18T10:00:00",
            "tipo_alimentazione": benzina.id_alimentazione,
            "importo_totale": "-40.00",
            "quantita": "10.000",
            "chilometraggio": 51000,
            "completamento": "COMPLETO",
        },
    )

    assert response.status_code == 422