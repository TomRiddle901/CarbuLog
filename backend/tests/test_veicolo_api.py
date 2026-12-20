from datetime import datetime

from app.core.security import create_access_token
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.alimentazione import Alimentazione
from app.models.veicolo_alimentazione import VeicoloAlimentazione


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


def crea_veicolo(db, proprietario, alimentazioni=None, nome="Auto test"):
    veicolo = Veicolo(
        proprietario_id=proprietario.id_utente,
        nome_personalizzato=nome,
        marca="Fiat",
        modello="Panda",
    )
    db.add(veicolo)
    db.flush()

    for alimentazione in alimentazioni or []:
        associa_alimentazione(db, veicolo, alimentazione)

    return veicolo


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


def headers(utente):
    token = create_access_token(utente.id_utente)
    return {"Authorization": f"Bearer {token}"}


def crea_dati_base(db):
    proprietario = crea_utente(db)
    benzina = crea_alimentazione(db)
    veicolo = crea_veicolo(
        db,
        proprietario,
        [benzina],
    )
    return proprietario, veicolo, benzina


def dati_veicolo(alimentazioni, **override):
    dati = {
        "nome_personalizzato": "La mia auto",
        "marca": "Fiat",
        "modello": "Panda",
        "alimentazioni": alimentazioni,
    }
    dati.update(override)
    return dati


# --------------------------------------------------
# AUTENTICAZIONE
# --------------------------------------------------

def test_elenco_veicoli_senza_autenticazione(client):
    response = client.get("/api/veicoli")
    assert response.status_code == 401


def test_dettaglio_veicolo_senza_autenticazione(client, db):
    _, veicolo, _ = crea_dati_base(db)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}"
    )

    assert response.status_code == 401


def test_creazione_veicolo_senza_autenticazione(client, db):
    alimentazione = crea_alimentazione(db)

    response = client.post(
        "/api/veicoli",
        json=dati_veicolo([alimentazione.id_alimentazione]),
    )

    assert response.status_code == 401


# --------------------------------------------------
# PROPRIETARIO
# --------------------------------------------------

def test_proprietario_visualizza_elenco_veicoli(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    response = client.get(
        "/api/veicoli",
        headers=headers(proprietario),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id_veicolo"] == veicolo.id_veicolo


def test_proprietario_visualizza_dettaglio_veicolo(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(proprietario),
    )

    assert response.status_code == 200

    dati = response.json()

    assert dati["id_veicolo"] == veicolo.id_veicolo
    assert dati["nome_personalizzato"] == "Auto test"
    assert len(dati["alimentazioni"]) == 1
    assert dati["alimentazioni"][0]["id_alimentazione"] == benzina.id_alimentazione


def test_proprietario_crea_veicolo(client, db):
    proprietario = crea_utente(db)
    benzina = crea_alimentazione(db)

    response = client.post(
        "/api/veicoli",
        headers=headers(proprietario),
        json=dati_veicolo([benzina.id_alimentazione]),
    )

    assert response.status_code == 201

    dati = response.json()

    assert dati["nome_personalizzato"] == "La mia auto"
    assert dati["marca"] == "Fiat"
    assert dati["modello"] == "Panda"
    assert len(dati["alimentazioni"]) == 1
    assert dati["alimentazioni"][0]["id_alimentazione"] == benzina.id_alimentazione


def test_proprietario_crea_veicolo_con_piu_alimentazioni(client, db):
    proprietario = crea_utente(db)
    benzina = crea_alimentazione(db, "Benzina", "L")
    gpl = crea_alimentazione(db, "GPL", "L")

    response = client.post(
        "/api/veicoli",
        headers=headers(proprietario),
        json=dati_veicolo([
            benzina.id_alimentazione,
            gpl.id_alimentazione,
        ]),
    )

    assert response.status_code == 201
    assert len(response.json()["alimentazioni"]) == 2


def test_proprietario_modifica_veicolo(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(proprietario),
        json={
            "nome_personalizzato": "Auto modificata",
            "chilometraggio": 50000,
        },
    )

    assert response.status_code == 200
    assert response.json()["nome_personalizzato"] == "Auto modificata"
    assert response.json()["chilometraggio"] == 50000


def test_proprietario_modifica_alimentazioni(client, db):
    proprietario, veicolo, benzina = crea_dati_base(db)
    gpl = crea_alimentazione(db, "GPL", "L")

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(proprietario),
        json={
            "alimentazioni": [
                benzina.id_alimentazione,
                gpl.id_alimentazione,
            ]
        },
    )

    assert response.status_code == 200
    assert len(response.json()["alimentazioni"]) == 2


def test_proprietario_elimina_veicolo(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)
    veicolo_id = veicolo.id_veicolo

    response = client.delete(
        f"/api/veicoli/{veicolo_id}",
        headers=headers(proprietario),
    )

    assert response.status_code == 204
    assert db.get(Veicolo, veicolo_id) is None


# --------------------------------------------------
# COLLABORATORE
# --------------------------------------------------

def test_collaboratore_visualizza_elenco_veicoli(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    response = client.get(
        "/api/veicoli",
        headers=headers(collaboratore),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id_veicolo"] == veicolo.id_veicolo


def test_collaboratore_visualizza_dettaglio_veicolo(client, db):
    _, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 200
    assert response.json()["id_veicolo"] == veicolo.id_veicolo


def test_collaboratore_non_puo_modificare_veicolo(client, db):
    _, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(collaboratore),
        json={"nome_personalizzato": "Modifica non autorizzata"},
    )

    assert response.status_code == 403


def test_collaboratore_non_puo_eliminare_veicolo(client, db):
    _, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 403
    assert db.get(Veicolo, veicolo.id_veicolo) is not None


def test_collaboratore_non_puo_creare_veicolo_per_altro_utente(client, db):
    _, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")
    benzina = crea_alimentazione(db, "GPL", "L")

    crea_condivisione(db, collaboratore, veicolo)

    response = client.post(
        "/api/veicoli",
        headers=headers(collaboratore),
        json=dati_veicolo([benzina.id_alimentazione]),
    )

    assert response.status_code == 201

    # Il nuovo veicolo appartiene al collaboratore, non al proprietario
    nuovo_veicolo_id = response.json()["id_veicolo"]
    nuovo_veicolo = db.get(Veicolo, nuovo_veicolo_id)

    assert nuovo_veicolo.proprietario_id == collaboratore.id_utente


# --------------------------------------------------
# ACCESSO E AUTORIZZAZIONI
# --------------------------------------------------

def test_utente_senza_condivisione_non_visualizza_veicolo(client, db):
    _, veicolo, _ = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(altro_utente),
    )

    assert response.status_code == 404


def test_collaboratore_con_condivisione_in_attesa_non_accede(client, db):
    _, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="IN_ATTESA",
    )

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 404


def test_collaboratore_con_condivisione_revocata_non_accede(client, db):
    _, veicolo, _ = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(
        db,
        collaboratore,
        veicolo,
        stato="REVOCATA",
    )

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 404


def test_veicolo_inesistente(client, db):
    utente = crea_utente(db)

    response = client.get(
        "/api/veicoli/99999",
        headers=headers(utente),
    )

    assert response.status_code == 404


# --------------------------------------------------
# VALIDAZIONE
# --------------------------------------------------

def test_creazione_veicolo_senza_alimentazioni(client, db):
    proprietario = crea_utente(db)

    response = client.post(
        "/api/veicoli",
        headers=headers(proprietario),
        json=dati_veicolo([]),
    )

    assert response.status_code == 422


def test_creazione_veicolo_con_alimentazione_inesistente(client, db):
    proprietario = crea_utente(db)

    response = client.post(
        "/api/veicoli",
        headers=headers(proprietario),
        json=dati_veicolo([99999]),
    )

    assert response.status_code == 404


def test_creazione_veicolo_con_alimentazioni_duplicate(client, db):
    proprietario = crea_utente(db)
    benzina = crea_alimentazione(db)

    response = client.post(
        "/api/veicoli",
        headers=headers(proprietario),
        json=dati_veicolo([
            benzina.id_alimentazione,
            benzina.id_alimentazione,
        ]),
    )

    assert response.status_code == 422


def test_creazione_veicolo_con_nome_vuoto(client, db):
    proprietario = crea_utente(db)
    benzina = crea_alimentazione(db)

    response = client.post(
        "/api/veicoli",
        headers=headers(proprietario),
        json=dati_veicolo(
            [benzina.id_alimentazione],
            nome_personalizzato="   ",
        ),
    )

    assert response.status_code == 422


def test_modifica_veicolo_senza_campi(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(proprietario),
        json={},
    )

    assert response.status_code == 422


def test_modifica_veicolo_con_nome_null(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(proprietario),
        json={"nome_personalizzato": None},
    )

    assert response.status_code == 422


def test_modifica_veicolo_con_alimentazioni_vuote(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(proprietario),
        json={"alimentazioni": []},
    )

    assert response.status_code == 422


def test_modifica_veicolo_con_alimentazione_inesistente(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}",
        headers=headers(proprietario),
        json={"alimentazioni": [99999]},
    )

    assert response.status_code == 404