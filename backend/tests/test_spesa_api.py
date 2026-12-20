from datetime import date
from decimal import Decimal

from app.core.security import create_access_token
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.categoria_spesa import CategoriaSpesa
from app.models.spesa import Spesa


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
    from datetime import datetime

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


def crea_categoria(db, nome="Carburante", utente_id=None):
    categoria = CategoriaSpesa(
        nome=nome,
        utente_id=utente_id,
    )
    db.add(categoria)
    db.flush()
    return categoria


def crea_spesa(db, veicolo, utente, categoria):
    spesa = Spesa(
        veicolo_id=veicolo.id_veicolo,
        utente_id=utente.id_utente,
        categoria_id=categoria.id_categoria,
        importo=Decimal("40.00"),
        data_spesa=date(2026, 12, 17),
        descrizione="Spesa di test",
    )
    db.add(spesa)
    db.flush()
    return spesa


def headers(utente):
    token = create_access_token(utente.id_utente)
    return {"Authorization": f"Bearer {token}"}


def crea_dati_base(db):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)
    categoria = crea_categoria(db)

    return proprietario, veicolo, categoria


def dati_spesa(categoria_id, **override):
    dati = {
        "categoria_id": categoria_id,
        "importo": "40.00",
        "data_spesa": "2026-12-18",
        "descrizione": "Rifornimento carburante",
    }
    dati.update(override)
    return dati


# --------------------------------------------------
# AUTENTICAZIONE
# --------------------------------------------------

def test_lista_spese_senza_autenticazione(client, db):
    _, veicolo, _ = crea_dati_base(db)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/spese"
    )

    assert response.status_code == 401


def test_creazione_spesa_senza_autenticazione(client, db):
    _, veicolo, categoria = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
        json=dati_spesa(categoria.id_categoria),
    )

    assert response.status_code == 401


# --------------------------------------------------
# PROPRIETARIO
# --------------------------------------------------

def test_proprietario_visualizza_spese(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)

    crea_spesa(db, veicolo, proprietario, categoria)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
        headers=headers(proprietario),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["veicolo_id"] == veicolo.id_veicolo
    assert response.json()[0]["utente_id"] == proprietario.id_utente


def test_proprietario_crea_spesa(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
        headers=headers(proprietario),
        json=dati_spesa(categoria.id_categoria),
    )

    assert response.status_code == 201

    dati = response.json()

    assert dati["veicolo_id"] == veicolo.id_veicolo
    assert dati["utente_id"] == proprietario.id_utente
    assert dati["categoria_id"] == categoria.id_categoria
    assert Decimal(dati["importo"]) == Decimal("40.00")
    assert dati["descrizione"] == "Rifornimento carburante"


def test_proprietario_modifica_spesa(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)

    spesa = crea_spesa(db, veicolo, proprietario, categoria)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/spese/{spesa.id_spesa}",
        headers=headers(proprietario),
        json={"descrizione": "Descrizione modificata"},
    )

    assert response.status_code == 200
    assert response.json()["descrizione"] == "Descrizione modificata"


def test_proprietario_elimina_spesa(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)

    spesa = crea_spesa(db, veicolo, proprietario, categoria)
    spesa_id = spesa.id_spesa

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/spese/{spesa_id}",
        headers=headers(proprietario),
    )

    assert response.status_code == 204
    assert db.get(Spesa, spesa_id) is None


# --------------------------------------------------
# COLLABORATORE
# --------------------------------------------------

def test_collaboratore_visualizza_spese(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    crea_spesa(db, veicolo, proprietario, categoria)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
        headers=headers(collaboratore),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_collaboratore_crea_spesa(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
        headers=headers(collaboratore),
        json=dati_spesa(categoria.id_categoria),
    )

    assert response.status_code == 201
    assert response.json()["utente_id"] == collaboratore.id_utente


def test_collaboratore_modifica_propria_spesa(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    spesa = crea_spesa(db, veicolo, collaboratore, categoria)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/spese/{spesa.id_spesa}",
        headers=headers(collaboratore),
        json={"descrizione": "Modificata dal collaboratore"},
    )

    assert response.status_code == 200
    assert response.json()["descrizione"] == "Modificata dal collaboratore"


def test_collaboratore_non_modifica_spesa_altrui(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    spesa = crea_spesa(db, veicolo, proprietario, categoria)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/spese/{spesa.id_spesa}",
        headers=headers(collaboratore),
        json={"descrizione": "Modifica non autorizzata"},
    )

    assert response.status_code == 403


def test_collaboratore_elimina_propria_spesa(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    spesa = crea_spesa(db, veicolo, collaboratore, categoria)
    spesa_id = spesa.id_spesa

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/spese/{spesa_id}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 204
    assert db.get(Spesa, spesa_id) is None


def test_collaboratore_non_elimina_spesa_altrui(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    spesa = crea_spesa(db, veicolo, proprietario, categoria)

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/spese/{spesa.id_spesa}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 403


# --------------------------------------------------
# ACCESSO E AUTORIZZAZIONI
# --------------------------------------------------

def test_utente_senza_condivisione_non_visualizza_spese(client, db):
    _, veicolo, _ = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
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
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
        headers=headers(collaboratore),
    )

    assert response.status_code == 404


def test_veicolo_inesistente(client, db):
    utente = crea_utente(db)

    response = client.get(
        "/api/veicoli/99999/spese",
        headers=headers(utente),
    )

    assert response.status_code == 404


def test_spesa_inesistente(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/spese/99999",
        headers=headers(proprietario),
        json={"descrizione": "Modifica"},
    )

    assert response.status_code == 404


def test_spesa_appartenente_a_un_altro_veicolo(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)
    altro_veicolo = crea_veicolo(
        db,
        proprietario,
        nome="Seconda auto",
    )

    spesa = crea_spesa(db, veicolo, proprietario, categoria)

    response = client.patch(
        f"/api/veicoli/{altro_veicolo.id_veicolo}/spese/{spesa.id_spesa}",
        headers=headers(proprietario),
        json={"descrizione": "Modifica"},
    )

    assert response.status_code == 404


def test_creazione_spesa_con_categoria_di_altro_utente(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")
    categoria = crea_categoria(
        db,
        nome="Categoria privata",
        utente_id=altro_utente.id_utente,
    )

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
        headers=headers(proprietario),
        json=dati_spesa(categoria.id_categoria),
    )

    assert response.status_code == 403


# --------------------------------------------------
# VALIDAZIONE
# --------------------------------------------------

def test_creazione_spesa_con_importo_negativo(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
        headers=headers(proprietario),
        json=dati_spesa(
            categoria.id_categoria,
            importo="-10.00",
        ),
    )

    assert response.status_code == 422


def test_creazione_spesa_con_categoria_inesistente(client, db):
    proprietario, veicolo, _ = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/spese",
        headers=headers(proprietario),
        json=dati_spesa(99999),
    )

    assert response.status_code == 404


def test_modifica_spesa_senza_campi(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)
    spesa = crea_spesa(db, veicolo, proprietario, categoria)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/spese/{spesa.id_spesa}",
        headers=headers(proprietario),
        json={},
    )

    assert response.status_code == 422


def test_modifica_spesa_con_importo_null(client, db):
    proprietario, veicolo, categoria = crea_dati_base(db)
    spesa = crea_spesa(db, veicolo, proprietario, categoria)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/spese/{spesa.id_spesa}",
        headers=headers(proprietario),
        json={"importo": None},
    )

    assert response.status_code == 422