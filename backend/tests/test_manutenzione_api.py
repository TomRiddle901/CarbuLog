from datetime import date, datetime
from decimal import Decimal

from app.core.security import create_access_token
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.manutenzione import Manutenzione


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


def crea_manutenzione(db, veicolo, utente):
    manutenzione = Manutenzione(
        veicolo_id=veicolo.id_veicolo,
        utente_id=utente.id_utente,
        tipo="Tagliando",
        descrizione="Tagliando ordinario",
        data_intervento=date(2026, 12, 17),
        chilometraggio=50000,
        costo=Decimal("125.50"),
        prossima_scadenza=date(2027, 12, 17),
        prossimo_chilometraggio=65000,
    )
    db.add(manutenzione)
    db.flush()
    return manutenzione


def headers(utente):
    token = create_access_token(utente.id_utente)
    return {"Authorization": f"Bearer {token}"}


def crea_dati_base(db):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)

    return proprietario, veicolo


def dati_manutenzione(**override):
    dati = {
        "tipo": "Tagliando",
        "descrizione": "Tagliando ordinario",
        "data_intervento": "2026-12-18",
        "chilometraggio": 50000,
        "costo": "125.50",
        "prossima_scadenza": "2027-12-18",
        "prossimo_chilometraggio": 65000,
    }
    dati.update(override)
    return dati


# --------------------------------------------------
# AUTENTICAZIONE
# --------------------------------------------------

def test_lista_manutenzioni_senza_autenticazione(client, db):
    _, veicolo = crea_dati_base(db)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni"
    )

    assert response.status_code == 401


def test_creazione_manutenzione_senza_autenticazione(client, db):
    _, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        json=dati_manutenzione(),
    )

    assert response.status_code == 401


# --------------------------------------------------
# PROPRIETARIO
# --------------------------------------------------

def test_proprietario_visualizza_manutenzioni(client, db):
    proprietario, veicolo = crea_dati_base(db)

    crea_manutenzione(db, veicolo, proprietario)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["veicolo_id"] == veicolo.id_veicolo
    assert response.json()[0]["utente_id"] == proprietario.id_utente
    assert response.json()[0]["tipo"] == "Tagliando"


def test_proprietario_crea_manutenzione(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
        json=dati_manutenzione(),
    )

    assert response.status_code == 201

    dati = response.json()

    assert dati["veicolo_id"] == veicolo.id_veicolo
    assert dati["utente_id"] == proprietario.id_utente
    assert dati["tipo"] == "Tagliando"
    assert dati["descrizione"] == "Tagliando ordinario"
    assert dati["chilometraggio"] == 50000
    assert Decimal(dati["costo"]) == Decimal("125.50")
    assert dati["prossima_scadenza"] == "2027-12-18"
    assert dati["prossimo_chilometraggio"] == 65000


def test_proprietario_modifica_manutenzione(client, db):
    proprietario, veicolo = crea_dati_base(db)

    manutenzione = crea_manutenzione(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(proprietario),
        json={
            "descrizione": "Tagliando completo",
            "costo": "180.00",
        },
    )

    assert response.status_code == 200
    assert response.json()["descrizione"] == "Tagliando completo"
    assert Decimal(response.json()["costo"]) == Decimal("180.00")


def test_proprietario_elimina_manutenzione(client, db):
    proprietario, veicolo = crea_dati_base(db)

    manutenzione = crea_manutenzione(db, veicolo, proprietario)
    manutenzione_id = manutenzione.id_manutenzione

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione_id}",
        headers=headers(proprietario),
    )

    assert response.status_code == 204
    assert db.get(Manutenzione, manutenzione_id) is None


# --------------------------------------------------
# COLLABORATORE
# --------------------------------------------------

def test_collaboratore_visualizza_tutte_le_manutenzioni(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    crea_manutenzione(db, veicolo, proprietario)
    crea_manutenzione(db, veicolo, collaboratore)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(collaboratore),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_collaboratore_crea_manutenzione(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(collaboratore),
        json=dati_manutenzione(),
    )

    assert response.status_code == 201
    assert response.json()["utente_id"] == collaboratore.id_utente


def test_collaboratore_modifica_propria_manutenzione(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    manutenzione = crea_manutenzione(db, veicolo, collaboratore)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(collaboratore),
        json={"descrizione": "Modificata dal collaboratore"},
    )

    assert response.status_code == 200
    assert response.json()["descrizione"] == "Modificata dal collaboratore"


def test_collaboratore_non_modifica_manutenzione_altrui(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    manutenzione = crea_manutenzione(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(collaboratore),
        json={"descrizione": "Modifica non autorizzata"},
    )

    assert response.status_code == 403


def test_collaboratore_elimina_propria_manutenzione(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    manutenzione = crea_manutenzione(db, veicolo, collaboratore)
    manutenzione_id = manutenzione.id_manutenzione

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione_id}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 204
    assert db.get(Manutenzione, manutenzione_id) is None


def test_collaboratore_non_elimina_manutenzione_altrui(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    manutenzione = crea_manutenzione(db, veicolo, proprietario)

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 403


# --------------------------------------------------
# ACCESSO E AUTORIZZAZIONI
# --------------------------------------------------

def test_utente_senza_condivisione_non_visualizza_manutenzioni(client, db):
    _, veicolo = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(altro_utente),
    )

    assert response.status_code == 404


def test_collaboratore_con_condivisione_in_attesa_non_accede(client, db):
    _, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="IN_ATTESA",
    )

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(collaboratore),
    )

    assert response.status_code == 404


def test_collaboratore_con_condivisione_revocata_non_accede(client, db):
    _, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="REVOCATA",
    )

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(collaboratore),
    )

    assert response.status_code == 404


def test_veicolo_inesistente(client, db):
    utente = crea_utente(db)

    response = client.get(
        "/api/veicoli/99999/manutenzioni",
        headers=headers(utente),
    )

    assert response.status_code == 404


def test_manutenzione_inesistente(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/99999",
        headers=headers(proprietario),
        json={"descrizione": "Modifica"},
    )

    assert response.status_code == 404


def test_manutenzione_appartenente_a_un_altro_veicolo(client, db):
    proprietario, veicolo = crea_dati_base(db)

    altro_veicolo = crea_veicolo(
        db,
        proprietario,
        nome="Seconda auto",
    )

    manutenzione = crea_manutenzione(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{altro_veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(proprietario),
        json={"descrizione": "Modifica"},
    )

    assert response.status_code == 404


# --------------------------------------------------
# VALIDAZIONE
# --------------------------------------------------

def test_creazione_manutenzione_con_tipo_vuoto(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
        json=dati_manutenzione(tipo="   "),
    )

    assert response.status_code == 422


def test_creazione_manutenzione_con_descrizione_vuota(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
        json=dati_manutenzione(descrizione="   "),
    )

    assert response.status_code == 422


def test_creazione_manutenzione_con_chilometraggio_negativo(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
        json=dati_manutenzione(chilometraggio=-1),
    )

    assert response.status_code == 422


def test_creazione_manutenzione_con_costo_negativo(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
        json=dati_manutenzione(costo="-10.00"),
    )

    assert response.status_code == 422


def test_creazione_manutenzione_con_prossimo_chilometraggio_negativo(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
        json=dati_manutenzione(prossimo_chilometraggio=-1),
    )

    assert response.status_code == 422


def test_creazione_manutenzione_senza_scadenze(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
        json=dati_manutenzione(
            prossima_scadenza=None,
            prossimo_chilometraggio=None,
        ),
    )

    assert response.status_code == 201
    assert response.json()["prossima_scadenza"] is None
    assert response.json()["prossimo_chilometraggio"] is None


def test_creazione_manutenzione_con_sola_scadenza_data(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
        json=dati_manutenzione(prossimo_chilometraggio=None),
    )

    assert response.status_code == 201
    assert response.json()["prossima_scadenza"] == "2027-12-18"
    assert response.json()["prossimo_chilometraggio"] is None


def test_creazione_manutenzione_con_sola_scadenza_chilometraggio(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni",
        headers=headers(proprietario),
        json=dati_manutenzione(prossima_scadenza=None),
    )

    assert response.status_code == 201
    assert response.json()["prossima_scadenza"] is None
    assert response.json()["prossimo_chilometraggio"] == 65000


def test_modifica_manutenzione_senza_campi(client, db):
    proprietario, veicolo = crea_dati_base(db)
    manutenzione = crea_manutenzione(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(proprietario),
        json={},
    )

    assert response.status_code == 422


def test_modifica_manutenzione_con_tipo_null(client, db):
    proprietario, veicolo = crea_dati_base(db)
    manutenzione = crea_manutenzione(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(proprietario),
        json={"tipo": None},
    )

    assert response.status_code == 422


def test_modifica_manutenzione_con_descrizione_null(client, db):
    proprietario, veicolo = crea_dati_base(db)
    manutenzione = crea_manutenzione(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(proprietario),
        json={"descrizione": None},
    )

    assert response.status_code == 422


def test_modifica_manutenzione_azzera_costo(client, db):
    proprietario, veicolo = crea_dati_base(db)
    manutenzione = crea_manutenzione(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(proprietario),
        json={"costo": None},
    )

    assert response.status_code == 200
    assert response.json()["costo"] is None


def test_modifica_manutenzione_azzera_scadenze(client, db):
    proprietario, veicolo = crea_dati_base(db)
    manutenzione = crea_manutenzione(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/manutenzioni/{manutenzione.id_manutenzione}",
        headers=headers(proprietario),
        json={
            "prossima_scadenza": None,
            "prossimo_chilometraggio": None,
        },
    )

    assert response.status_code == 200
    assert response.json()["prossima_scadenza"] is None
    assert response.json()["prossimo_chilometraggio"] is None