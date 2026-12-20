from app.core.security import create_access_token
from app.models.utente import Utente
from app.models.categoria_spesa import CategoriaSpesa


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


def crea_categoria(db, nome, utente_id=None, categoria_padre_id=None):
    categoria = CategoriaSpesa(
        nome=nome,
        utente_id=utente_id,
        categoria_padre_id=categoria_padre_id,
    )
    db.add(categoria)
    db.flush()
    return categoria


def headers(utente):
    token = create_access_token(utente.id_utente)
    return {"Authorization": f"Bearer {token}"}


# --------------------------------------------------
# AUTENTICAZIONE
# --------------------------------------------------

def test_lista_categorie_senza_autenticazione(client):
    response = client.get("/api/categorie-spesa")

    assert response.status_code == 401


def test_creazione_categoria_senza_autenticazione(client):
    response = client.post(
        "/api/categorie-spesa",
        json={"nome": "Carburante"},
    )

    assert response.status_code == 401


# --------------------------------------------------
# VISUALIZZAZIONE
# --------------------------------------------------

def test_utente_visualizza_categorie_predefinite_e_proprie(client, db):
    utente = crea_utente(db)
    altro_utente = crea_utente(db, "altro@example.com")

    categoria_predefinita = crea_categoria(
        db,
        "Carburante",
    )

    categoria_propria = crea_categoria(
        db,
        "Manutenzione",
        utente_id=utente.id_utente,
    )

    crea_categoria(
        db,
        "Categoria altrui",
        utente_id=altro_utente.id_utente,
    )

    response = client.get(
        "/api/categorie-spesa",
        headers=headers(utente),
    )

    assert response.status_code == 200

    categorie = response.json()
    ids = {categoria["id_categoria"] for categoria in categorie}

    assert categoria_predefinita.id_categoria in ids
    assert categoria_propria.id_categoria in ids
    assert all(
        categoria["nome"] != "Categoria altrui"
        for categoria in categorie
    )


def test_utente_senza_categorie_visualizza_lista_vuota(client, db):
    utente = crea_utente(db)

    response = client.get(
        "/api/categorie-spesa",
        headers=headers(utente),
    )

    assert response.status_code == 200
    assert response.json() == []


# --------------------------------------------------
# CREAZIONE
# --------------------------------------------------

def test_utente_crea_categoria_personale(client, db):
    utente = crea_utente(db)

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={
            "nome": "Assicurazione",
            "descrizione": "Spese assicurative",
        },
    )

    assert response.status_code == 201

    dati = response.json()

    assert dati["nome"] == "Assicurazione"
    assert dati["descrizione"] == "Spese assicurative"
    assert dati["utente_id"] == utente.id_utente
    assert dati["categoria_padre_id"] is None


def test_utente_crea_categoria_senza_descrizione(client, db):
    utente = crea_utente(db)

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={"nome": "Bollo"},
    )

    assert response.status_code == 201
    assert response.json()["descrizione"] is None


def test_utente_crea_sottocategoria_di_categoria_predefinita(client, db):
    utente = crea_utente(db)
    categoria_padre = crea_categoria(db, "Manutenzione")

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={
            "nome": "Tagliando",
            "categoria_padre_id": categoria_padre.id_categoria,
        },
    )

    assert response.status_code == 201

    dati = response.json()

    assert dati["nome"] == "Tagliando"
    assert dati["utente_id"] == utente.id_utente
    assert dati["categoria_padre_id"] == categoria_padre.id_categoria


def test_utente_crea_sottocategoria_di_categoria_personale(client, db):
    utente = crea_utente(db)

    categoria_padre = crea_categoria(
        db,
        "Veicolo",
        utente_id=utente.id_utente,
    )

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={
            "nome": "Pneumatici",
            "categoria_padre_id": categoria_padre.id_categoria,
        },
    )

    assert response.status_code == 201
    assert response.json()["categoria_padre_id"] == categoria_padre.id_categoria


# --------------------------------------------------
# GERARCHIA E AUTORIZZAZIONI
# --------------------------------------------------

def test_creazione_categoria_con_genitore_inesistente(client, db):
    utente = crea_utente(db)

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={
            "nome": "Sottocategoria",
            "categoria_padre_id": 99999,
        },
    )

    assert response.status_code == 404


def test_utente_non_crea_sottocategoria_di_categoria_altrui(client, db):
    utente = crea_utente(db)
    altro_utente = crea_utente(db, "altro@example.com")

    categoria_altrui = crea_categoria(
        db,
        "Categoria privata",
        utente_id=altro_utente.id_utente,
    )

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={
            "nome": "Sottocategoria",
            "categoria_padre_id": categoria_altrui.id_categoria,
        },
    )

    assert response.status_code == 403


def test_utente_non_crea_sottocategoria_di_terzo_livello(client, db):
    utente = crea_utente(db)

    categoria_padre = crea_categoria(
        db,
        "Categoria principale",
        utente_id=utente.id_utente,
    )

    sottocategoria = crea_categoria(
        db,
        "Sottocategoria",
        utente_id=utente.id_utente,
        categoria_padre_id=categoria_padre.id_categoria,
    )

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={
            "nome": "Terzo livello",
            "categoria_padre_id": sottocategoria.id_categoria,
        },
    )

    assert response.status_code == 400


# --------------------------------------------------
# DUPLICATI E VALIDAZIONE
# --------------------------------------------------

def test_utente_non_crea_categoria_duplicata(client, db):
    utente = crea_utente(db)

    crea_categoria(
        db,
        "Carburante",
        utente_id=utente.id_utente,
    )

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={"nome": "Carburante"},
    )

    assert response.status_code == 409


def test_utente_non_crea_sottocategoria_duplicata(client, db):
    utente = crea_utente(db)

    categoria_padre = crea_categoria(
        db,
        "Veicolo",
        utente_id=utente.id_utente,
    )

    crea_categoria(
        db,
        "Pneumatici",
        utente_id=utente.id_utente,
        categoria_padre_id=categoria_padre.id_categoria,
    )

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={
            "nome": "Pneumatici",
            "categoria_padre_id": categoria_padre.id_categoria,
        },
    )

    assert response.status_code == 409


def test_utente_puo_creare_stesso_nome_sotto_genitori_diversi(client, db):
    utente = crea_utente(db)

    primo_padre = crea_categoria(
        db,
        "Auto",
        utente_id=utente.id_utente,
    )

    secondo_padre = crea_categoria(
        db,
        "Moto",
        utente_id=utente.id_utente,
    )

    prima = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={
            "nome": "Manutenzione",
            "categoria_padre_id": primo_padre.id_categoria,
        },
    )

    seconda = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={
            "nome": "Manutenzione",
            "categoria_padre_id": secondo_padre.id_categoria,
        },
    )

    assert prima.status_code == 201
    assert seconda.status_code == 201


def test_creazione_categoria_con_nome_vuoto(client, db):
    utente = crea_utente(db)

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={"nome": ""},
    )

    assert response.status_code == 422


def test_creazione_categoria_con_nome_solo_spazi(client, db):
    utente = crea_utente(db)

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={"nome": "   "},
    )

    assert response.status_code == 422


def test_creazione_categoria_senza_nome(client, db):
    utente = crea_utente(db)

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={"descrizione": "Senza nome"},
    )

    assert response.status_code == 422


def test_creazione_categoria_con_nome_troppo_lungo(client, db):
    utente = crea_utente(db)

    response = client.post(
        "/api/categorie-spesa",
        headers=headers(utente),
        json={"nome": "A" * 201},
    )

    assert response.status_code == 422