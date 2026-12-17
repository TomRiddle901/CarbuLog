
import pytest

from fastapi import HTTPException

from app.models.utente import Utente
from app.models.categoria_spesa import CategoriaSpesa

from app.schemas.categoria_spesa import CategoriaSpesaCreate

from app.services.categoria_spesa_service import (
    get_categorie,
    verifica_categoria_padre,
    verifica_unicita,
    crea_categoria as crea_categoria_service
)


# Helper per la creazione dei dati di test

def crea_utente(db, nome, email):
    utente = Utente(
        nome=nome,
        email=email,
        password_hash="hash_test"
    )

    db.add(utente)
    db.flush()

    return utente


def inserisci_categoria(
    db,
    nome,
    utente_id=None,
    categoria_padre_id=None
):
    categoria = CategoriaSpesa(
        nome=nome,
        utente_id=utente_id,
        categoria_padre_id=categoria_padre_id
    )

    db.add(categoria)
    db.flush()

    return categoria


# Test visualizzazione categorie

def test_get_categorie_predefinite_e_personalizzate(db):
    utente = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")

    categoria_predefinita = inserisci_categoria(
        db,
        "Carburante"
    )

    categoria_propria = inserisci_categoria(
        db,
        "Spese personali",
        utente.id_utente
    )

    categoria_altrui = inserisci_categoria(
        db,
        "Spese di Luca",
        altro_utente.id_utente
    )

    risultato = get_categorie(db, utente.id_utente)

    id_categorie = {
        categoria.id_categoria
        for categoria in risultato
    }

    assert categoria_predefinita.id_categoria in id_categorie
    assert categoria_propria.id_categoria in id_categorie
    assert categoria_altrui.id_categoria not in id_categorie


def test_get_categorie_utente_senza_categorie_personalizzate(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    categoria = inserisci_categoria(db, "Carburante")

    risultato = get_categorie(db, utente.id_utente)

    assert len(risultato) == 1
    assert risultato[0].id_categoria == categoria.id_categoria


# Test verifica categoria padre

def test_categoria_padre_predefinita_accessibile(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    categoria = inserisci_categoria(db, "Trasporti")

    risultato = verifica_categoria_padre(
        db,
        categoria.id_categoria,
        utente.id_utente
    )

    assert risultato.id_categoria == categoria.id_categoria


def test_categoria_padre_personalizzata_propria_accessibile(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    categoria = inserisci_categoria(
        db,
        "Spese personali",
        utente.id_utente
    )

    risultato = verifica_categoria_padre(
        db,
        categoria.id_categoria,
        utente.id_utente
    )

    assert risultato.id_categoria == categoria.id_categoria


def test_categoria_padre_personalizzata_altrui_negata(db):
    utente = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")

    categoria = inserisci_categoria(
        db,
        "Spese personali",
        altro_utente.id_utente
    )

    with pytest.raises(HTTPException) as errore:
        verifica_categoria_padre(
            db,
            categoria.id_categoria,
            utente.id_utente
        )

    assert errore.value.status_code == 403


def test_categoria_padre_inesistente(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    with pytest.raises(HTTPException) as errore:
        verifica_categoria_padre(
            db,
            9999,
            utente.id_utente
        )

    assert errore.value.status_code == 404


def test_non_si_puo_creare_sottocategoria_di_una_sottocategoria(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    categoria_padre = inserisci_categoria(db, "Trasporti")

    sottocategoria = inserisci_categoria(
        db,
        "Automobile",
        utente.id_utente,
        categoria_padre.id_categoria
    )

    with pytest.raises(HTTPException) as errore:
        verifica_categoria_padre(
            db,
            sottocategoria.id_categoria,
            utente.id_utente
        )

    assert errore.value.status_code == 400


# Test creazione categorie principali

def test_creazione_categoria_principale_personalizzata(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    dati = CategoriaSpesaCreate(
        nome="Spese personali",
        descrizione="Le mie spese"
    )

    risultato = crea_categoria_service(
        db,
        utente.id_utente,
        dati
    )

    assert risultato.id_categoria is not None
    assert risultato.utente_id == utente.id_utente
    assert risultato.categoria_padre_id is None
    assert risultato.nome == "Spese personali"
    assert risultato.descrizione == "Le mie spese"


# Test creazione sottocategorie

def test_creazione_sottocategoria_sotto_categoria_predefinita(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    categoria_padre = inserisci_categoria(
        db,
        "Trasporti"
    )

    dati = CategoriaSpesaCreate(
        nome="Parcheggi",
        categoria_padre_id=categoria_padre.id_categoria
    )

    risultato = crea_categoria_service(
        db,
        utente.id_utente,
        dati
    )

    assert risultato.utente_id == utente.id_utente
    assert risultato.categoria_padre_id == categoria_padre.id_categoria
    assert risultato.nome == "Parcheggi"


def test_creazione_sottocategoria_sotto_categoria_personalizzata_propria(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    categoria_padre = inserisci_categoria(
        db,
        "Spese personali",
        utente.id_utente
    )

    dati = CategoriaSpesaCreate(
        nome="Abbonamenti",
        categoria_padre_id=categoria_padre.id_categoria
    )

    risultato = crea_categoria_service(
        db,
        utente.id_utente,
        dati
    )

    assert risultato.utente_id == utente.id_utente
    assert risultato.categoria_padre_id == categoria_padre.id_categoria


def test_creazione_sottocategoria_sotto_categoria_altrui_negata(db):
    utente = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")

    categoria_padre = inserisci_categoria(
        db,
        "Spese personali",
        altro_utente.id_utente
    )

    dati = CategoriaSpesaCreate(
        nome="Abbonamenti",
        categoria_padre_id=categoria_padre.id_categoria
    )

    with pytest.raises(HTTPException) as errore:
        crea_categoria_service(
            db,
            utente.id_utente,
            dati
        )

    assert errore.value.status_code == 403


def test_creazione_sottocategoria_con_padre_inesistente(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    dati = CategoriaSpesaCreate(
        nome="Parcheggi",
        categoria_padre_id=9999
    )

    with pytest.raises(HTTPException) as errore:
        crea_categoria_service(
            db,
            utente.id_utente,
            dati
        )

    assert errore.value.status_code == 404


# Test unicità categorie

def test_categoria_duplicata_negata(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    inserisci_categoria(
        db,
        "Carburante",
        utente.id_utente
    )

    dati = CategoriaSpesaCreate(
        nome="Carburante"
    )

    with pytest.raises(HTTPException) as errore:
        crea_categoria_service(
            db,
            utente.id_utente,
            dati
        )

    assert errore.value.status_code == 409


def test_categoria_duplicata_con_maiuscole_diverse_negata(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    inserisci_categoria(
        db,
        "Carburante",
        utente.id_utente
    )

    dati = CategoriaSpesaCreate(
        nome="CARBURANTE"
    )

    with pytest.raises(HTTPException) as errore:
        crea_categoria_service(
            db,
            utente.id_utente,
            dati
        )

    assert errore.value.status_code == 409


def test_sottocategoria_duplicata_sotto_stesso_padre_negata(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    categoria_padre = inserisci_categoria(
        db,
        "Trasporti"
    )

    inserisci_categoria(
        db,
        "Parcheggi",
        utente.id_utente,
        categoria_padre.id_categoria
    )

    dati = CategoriaSpesaCreate(
        nome="PARCHEGGI",
        categoria_padre_id=categoria_padre.id_categoria
    )

    with pytest.raises(HTTPException) as errore:
        crea_categoria_service(
            db,
            utente.id_utente,
            dati
        )

    assert errore.value.status_code == 409


def test_stesso_nome_con_accenti_diversi_consentito(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    dati_accentato = CategoriaSpesaCreate(
        nome="Caffè"
    )

    dati_non_accentato = CategoriaSpesaCreate(
        nome="Caffe"
    )

    categoria_accentata = crea_categoria_service(
        db,
        utente.id_utente,
        dati_accentato
    )

    categoria_non_accentata = crea_categoria_service(
        db,
        utente.id_utente,
        dati_non_accentato
    )

    assert categoria_accentata.id_categoria != categoria_non_accentata.id_categoria


def test_stesso_nome_con_accenti_e_maiuscole_diverse_duplicato(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    inserisci_categoria(
        db,
        "Caffè",
        utente.id_utente
    )

    dati = CategoriaSpesaCreate(
        nome="CAFFÈ"
    )

    with pytest.raises(HTTPException) as errore:
        crea_categoria_service(
            db,
            utente.id_utente,
            dati
        )

    assert errore.value.status_code == 409


def test_stesso_nome_con_utenti_diversi_consentito(db):
    utente_a = crea_utente(db, "Mario", "mario@test.it")
    utente_b = crea_utente(db, "Luca", "luca@test.it")

    dati_a = CategoriaSpesaCreate(
        nome="Spese personali"
    )

    dati_b = CategoriaSpesaCreate(
        nome="Spese personali"
    )

    categoria_a = crea_categoria_service(
        db,
        utente_a.id_utente,
        dati_a
    )

    categoria_b = crea_categoria_service(
        db,
        utente_b.id_utente,
        dati_b
    )

    assert categoria_a.id_categoria != categoria_b.id_categoria
    assert categoria_a.utente_id != categoria_b.utente_id


# Test normalizzazione nomi

def test_nome_categoria_con_spazi_iniziali_e_finali(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    dati = CategoriaSpesaCreate(
        nome="  Carburante  "
    )

    risultato = crea_categoria_service(
        db,
        utente.id_utente,
        dati
    )

    assert risultato.nome == "Carburante"


def test_nome_categoria_con_soli_spazi_non_valido(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    dati = CategoriaSpesaCreate(
        nome="   "
    )

    with pytest.raises(HTTPException) as errore:
        crea_categoria_service(
            db,
            utente.id_utente,
            dati
        )

    assert errore.value.status_code == 422


# Test verifica unicità

def test_verifica_unicita_non_segnala_nome_disponibile(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    verifica_unicita(
        db,
        "Carburante",
        utente.id_utente,
        None
    )


def test_verifica_unicita_segnala_nome_esistente(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    inserisci_categoria(
        db,
        "Carburante",
        utente.id_utente
    )

    with pytest.raises(HTTPException) as errore:
        verifica_unicita(
            db,
            "CARBURANTE",
            utente.id_utente,
            None
        )

    assert errore.value.status_code == 409


# Test rollback

def test_rollback_creazione_categoria(db, monkeypatch):
    utente = crea_utente(db, "Mario", "mario@test.it")

    # Salviamo i dati iniziali prima di simulare l'errore.
    db.commit()

    dati = CategoriaSpesaCreate(
        nome="Categoria di test"
    )

    def crea_e_fallisce(db, categoria):
        db.add(categoria)
        db.flush()
        raise RuntimeError("Errore simulato durante la creazione")

    monkeypatch.setattr(
        "app.services.categoria_spesa_service.categoria_spesa_repository.create",
        crea_e_fallisce
    )

    with pytest.raises(RuntimeError):
        crea_categoria_service(
            db,
            utente.id_utente,
            dati
        )

    db.expire_all()

    categorie = db.query(CategoriaSpesa).filter_by(
        utente_id=utente.id_utente
    ).all()

    assert categorie == []