from datetime import date, datetime

import pytest
from pydantic import ValidationError

from app.core.security import create_access_token
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.promemoria import Promemoria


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


def crea_promemoria(db, veicolo, utente):
    promemoria = Promemoria(
        veicolo_id=veicolo.id_veicolo,
        utente_id=utente.id_utente,
        titolo="Scadenza tagliando",
        descrizione="Effettuare il tagliando",
        data_scadenza=date(2027, 12, 16),
        chilometraggio_scadenza=65000,
    )
    db.add(promemoria)
    db.flush()
    return promemoria


def headers(utente):
    token = create_access_token(utente.id_utente)
    return {"Authorization": f"Bearer {token}"}


def crea_dati_base(db):
    proprietario = crea_utente(db)
    veicolo = crea_veicolo(db, proprietario)

    return proprietario, veicolo


def dati_promemoria(**override):
    dati = {
        "titolo": "Scadenza tagliando",
        "descrizione": "Effettuare il tagliando",
        "data_scadenza": "2027-12-16",
        "chilometraggio_scadenza": 65000,
    }
    dati.update(override)
    return dati


# --------------------------------------------------
# AUTENTICAZIONE
# --------------------------------------------------

def test_lista_promemoria_senza_autenticazione(client, db):
    _, veicolo = crea_dati_base(db)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria"
    )

    assert response.status_code == 401


def test_creazione_promemoria_senza_autenticazione(client, db):
    _, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        json=dati_promemoria(),
    )

    assert response.status_code == 401


def test_modifica_promemoria_senza_autenticazione(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        json={"titolo": "Titolo modificato"},
    )

    assert response.status_code == 401


def test_eliminazione_promemoria_senza_autenticazione(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}"
    )

    assert response.status_code == 401


# --------------------------------------------------
# PROPRIETARIO
# --------------------------------------------------

def test_proprietario_visualizza_promemoria(client, db):
    proprietario, veicolo = crea_dati_base(db)

    crea_promemoria(db, veicolo, proprietario)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    dati = response.json()[0]

    assert dati["veicolo_id"] == veicolo.id_veicolo
    assert dati["utente_id"] == proprietario.id_utente
    assert dati["titolo"] == "Scadenza tagliando"
    assert dati["descrizione"] == "Effettuare il tagliando"
    assert dati["data_scadenza"] == "2027-12-16"
    assert dati["chilometraggio_scadenza"] == 65000
    assert dati["stato"] == "ATTIVO"


def test_proprietario_crea_promemoria(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati_promemoria(),
    )

    assert response.status_code == 201

    dati = response.json()

    assert dati["veicolo_id"] == veicolo.id_veicolo
    assert dati["utente_id"] == proprietario.id_utente
    assert dati["titolo"] == "Scadenza tagliando"
    assert dati["descrizione"] == "Effettuare il tagliando"
    assert dati["data_scadenza"] == "2027-12-16"
    assert dati["chilometraggio_scadenza"] == 65000
    assert dati["stato"] == "ATTIVO"


def test_proprietario_modifica_promemoria(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={
            "titolo": "Nuova scadenza",
            "stato": "COMPLETATO",
        },
    )

    assert response.status_code == 200
    assert response.json()["titolo"] == "Nuova scadenza"
    assert response.json()["stato"] == "COMPLETATO"


def test_proprietario_elimina_promemoria(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)
    promemoria_id = promemoria.id_promemoria

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria_id}",
        headers=headers(proprietario),
    )

    assert response.status_code == 204
    assert db.get(Promemoria, promemoria_id) is None


def test_proprietario_modifica_promemoria_del_collaboratore(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    promemoria = crea_promemoria(db, veicolo, collaboratore)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"titolo": "Modificato dal proprietario"},
    )

    assert response.status_code == 200
    assert response.json()["titolo"] == "Modificato dal proprietario"


def test_proprietario_elimina_promemoria_del_collaboratore(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    promemoria = crea_promemoria(db, veicolo, collaboratore)
    promemoria_id = promemoria.id_promemoria

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria_id}",
        headers=headers(proprietario),
    )

    assert response.status_code == 204
    assert db.get(Promemoria, promemoria_id) is None


# --------------------------------------------------
# COLLABORATORE
# --------------------------------------------------

def test_collaboratore_visualizza_tutti_i_promemoria(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    crea_promemoria(db, veicolo, proprietario)
    crea_promemoria(db, veicolo, collaboratore)

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(collaboratore),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_collaboratore_crea_promemoria(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(collaboratore),
        json=dati_promemoria(),
    )

    assert response.status_code == 201
    assert response.json()["utente_id"] == collaboratore.id_utente


def test_collaboratore_modifica_proprio_promemoria(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    promemoria = crea_promemoria(db, veicolo, collaboratore)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(collaboratore),
        json={"titolo": "Modificato dal collaboratore"},
    )

    assert response.status_code == 200
    assert response.json()["titolo"] == "Modificato dal collaboratore"


def test_collaboratore_non_modifica_promemoria_altrui(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(collaboratore),
        json={"titolo": "Modifica non autorizzata"},
    )

    assert response.status_code == 403


def test_collaboratore_elimina_proprio_promemoria(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    promemoria = crea_promemoria(db, veicolo, collaboratore)
    promemoria_id = promemoria.id_promemoria

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria_id}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 204
    assert db.get(Promemoria, promemoria_id) is None


def test_collaboratore_non_elimina_promemoria_altrui(client, db):
    proprietario, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.delete(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(collaboratore),
    )

    assert response.status_code == 403


# --------------------------------------------------
# ACCESSO E AUTORIZZAZIONI
# --------------------------------------------------

def test_utente_senza_condivisione_non_visualizza_promemoria(client, db):
    _, veicolo = crea_dati_base(db)
    altro_utente = crea_utente(db, "altro@example.com")

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(altro_utente),
    )

    assert response.status_code == 404


def test_collaboratore_con_condivisione_in_attesa_non_accede(client, db):
    _, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo, stato="IN_ATTESA")

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(collaboratore),
    )

    assert response.status_code == 404


def test_collaboratore_con_condivisione_revocata_non_accede(client, db):
    _, veicolo = crea_dati_base(db)
    collaboratore = crea_utente(db, "collaboratore@example.com")

    crea_condivisione(db, collaboratore, veicolo, stato="REVOCATA")

    response = client.get(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(collaboratore),
    )

    assert response.status_code == 404


def test_veicolo_inesistente(client, db):
    utente = crea_utente(db)

    response = client.get(
        "/api/veicoli/99999/promemoria",
        headers=headers(utente),
    )

    assert response.status_code == 404


def test_promemoria_inesistente(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/99999",
        headers=headers(proprietario),
        json={"titolo": "Modifica"},
    )

    assert response.status_code == 404


def test_promemoria_appartenente_a_un_altro_veicolo(client, db):
    proprietario, veicolo = crea_dati_base(db)
    altro_veicolo = crea_veicolo(
        db,
        proprietario,
        nome="Seconda auto",
    )

    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{altro_veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"titolo": "Modifica"},
    )

    assert response.status_code == 404


# --------------------------------------------------
# VALIDAZIONE CREAZIONE
# --------------------------------------------------

def test_creazione_promemoria_senza_titolo(client, db):
    proprietario, veicolo = crea_dati_base(db)

    dati = dati_promemoria()
    dati.pop("titolo")

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati,
    )

    assert response.status_code == 422


def test_creazione_promemoria_con_titolo_vuoto(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati_promemoria(titolo="   "),
    )

    assert response.status_code == 422


def test_creazione_promemoria_con_titolo_troppo_lungo(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati_promemoria(titolo="A" * 151),
    )

    assert response.status_code == 422


def test_creazione_promemoria_senza_scadenze(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati_promemoria(
            data_scadenza=None,
            chilometraggio_scadenza=None,
        ),
    )

    assert response.status_code == 422


def test_creazione_promemoria_con_chilometraggio_negativo(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati_promemoria(chilometraggio_scadenza=-1),
    )

    assert response.status_code == 422


def test_creazione_promemoria_con_sola_scadenza_data(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati_promemoria(chilometraggio_scadenza=None),
    )

    assert response.status_code == 201
    assert response.json()["data_scadenza"] == "2027-12-16"
    assert response.json()["chilometraggio_scadenza"] is None


def test_creazione_promemoria_con_sola_scadenza_chilometraggio(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati_promemoria(data_scadenza=None),
    )

    assert response.status_code == 201
    assert response.json()["data_scadenza"] is None
    assert response.json()["chilometraggio_scadenza"] == 65000


def test_creazione_promemoria_normalizza_testo(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati_promemoria(
            titolo="  Scadenza tagliando  ",
            descrizione="  Effettuare il tagliando  ",
        ),
    )

    assert response.status_code == 201
    assert response.json()["titolo"] == "Scadenza tagliando"
    assert response.json()["descrizione"] == "Effettuare il tagliando"


def test_creazione_promemoria_con_descrizione_vuota(client, db):
    proprietario, veicolo = crea_dati_base(db)

    response = client.post(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria",
        headers=headers(proprietario),
        json=dati_promemoria(descrizione="   "),
    )

    assert response.status_code == 201
    assert response.json()["descrizione"] is None


# --------------------------------------------------
# VALIDAZIONE MODIFICA
# --------------------------------------------------

def test_modifica_promemoria_senza_campi(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={},
    )

    assert response.status_code == 422


def test_modifica_promemoria_con_titolo_null(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"titolo": None},
    )

    assert response.status_code == 422


def test_modifica_promemoria_con_stato_non_valido(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"stato": "ATTIVA"},
    )

    assert response.status_code == 422


def test_modifica_promemoria_con_stato_null(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"stato": None},
    )

    assert response.status_code == 422


def test_modifica_promemoria_con_chilometraggio_negativo(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"chilometraggio_scadenza": -1},
    )

    assert response.status_code == 422


def test_modifica_promemoria_azzera_descrizione(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"descrizione": None},
    )

    assert response.status_code == 200
    assert response.json()["descrizione"] is None


def test_modifica_promemoria_mantiene_scadenza_chilometrica(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"data_scadenza": None},
    )

    assert response.status_code == 200
    assert response.json()["data_scadenza"] is None
    assert response.json()["chilometraggio_scadenza"] == 65000


def test_modifica_promemoria_mantiene_scadenza_data(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"chilometraggio_scadenza": None},
    )

    assert response.status_code == 200
    assert response.json()["data_scadenza"] == "2027-12-16"
    assert response.json()["chilometraggio_scadenza"] is None


def test_modifica_promemoria_non_rimuove_ultima_scadenza(client, db):
    proprietario, veicolo = crea_dati_base(db)

    promemoria = Promemoria(
        veicolo_id=veicolo.id_veicolo,
        utente_id=proprietario.id_utente,
        titolo="Scadenza tagliando",
        data_scadenza=date(2027, 12, 16),
        chilometraggio_scadenza=None,
        stato="ATTIVO",
    )
    db.add(promemoria)
    db.flush()

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"data_scadenza": None},
    )

    assert response.status_code == 422
    assert promemoria.data_scadenza == date(2027, 12, 16)


def test_modifica_promemoria_non_rimuove_entrambi_i_tipi_di_scadenza(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={
            "data_scadenza": None,
            "chilometraggio_scadenza": None,
        },
    )

    assert response.status_code == 422
    assert promemoria.data_scadenza == date(2027, 12, 16)
    assert promemoria.chilometraggio_scadenza == 65000


def test_modifica_promemoria_aggiorna_stato(client, db):
    proprietario, veicolo = crea_dati_base(db)
    promemoria = crea_promemoria(db, veicolo, proprietario)

    response = client.patch(
        f"/api/veicoli/{veicolo.id_veicolo}/promemoria/{promemoria.id_promemoria}",
        headers=headers(proprietario),
        json={"stato": "ARCHIVIATO"},
    )

    assert response.status_code == 200
    assert response.json()["stato"] == "ARCHIVIATO"