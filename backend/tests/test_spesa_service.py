import pytest

from datetime import date, datetime
from decimal import Decimal

from fastapi import HTTPException

from app.services.spesa_service import (
    verifica_accesso_veicolo,
    verifica_categoria,
    get_spese_veicolo,
    crea_spesa,
    modifica_spesa,
    elimina_spesa
)

from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.categoria_spesa import CategoriaSpesa
from app.models.spesa import Spesa

from app.schemas.spesa import SpesaCreate, SpesaUpdate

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


def crea_veicolo(db, proprietario_id):
    veicolo = Veicolo(
        nome_personalizzato="Auto_test",
        marca="Fiat",
        modello="Panda",
        proprietario_id=proprietario_id
    )

    db.add(veicolo)
    db.flush()

    return veicolo


def crea_condivisione(db, utente_id, veicolo_id, stato="ATTIVA"):
    condivisione = Condivisione(
        utente_id=utente_id,
        veicolo_id=veicolo_id,
        ruolo="COLLABORATORE",
        stato=stato,
        data_invito=datetime.now()
    )

    db.add(condivisione)
    db.flush()

    return condivisione


def crea_categoria(db, nome, utente_id=None):
    categoria = CategoriaSpesa(
        nome=nome,
        utente_id=utente_id
    )

    db.add(categoria)
    db.flush()

    return categoria


def inserisci_spesa_id(db, veicolo_id, utente_id, categoria_id, importo):
    spesa = Spesa(
        veicolo_id=veicolo_id,
        utente_id=utente_id,
        categoria_id=categoria_id,
        importo=Decimal(importo),
        data_spesa=date(2026, 12, 16),
        descrizione="Spesa di test"
    )

    db.add(spesa)
    db.flush()

    return spesa

# Test verifica accesso al veicolo

def test_accesso_proprietario(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    risultato = verifica_accesso_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    assert risultato.id_veicolo == veicolo.id_veicolo


def test_accesso_collaboratore_attivo(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo,
        "ATTIVA"
    )

    risultato = verifica_accesso_veicolo(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    assert risultato.id_veicolo == veicolo.id_veicolo


def test_accesso_negato_senza_condivisione(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    with pytest.raises(HTTPException) as errore:
        verifica_accesso_veicolo(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente
        )

    assert errore.value.status_code == 404

# Test verifica categorie

def test_categoria_predefinita_accessibile_a_tutti(db):
    utente = crea_utente(db, "Mario", "mario@test.it")
    categoria = crea_categoria(db, "Carburante")

    risultato = verifica_categoria(
        db,
        categoria.id_categoria,
        utente.id_utente
    )

    assert risultato.id_categoria == categoria.id_categoria


def test_categoria_personalizzata_accessibile_al_proprietario(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    categoria = crea_categoria(
        db,
        "Manutenzione auto",
        utente.id_utente
    )

    risultato = verifica_categoria(
        db,
        categoria.id_categoria,
        utente.id_utente
    )

    assert risultato.id_categoria == categoria.id_categoria


def test_categoria_personalizzata_di_altro_utente_negata(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")

    categoria = crea_categoria(
        db,
        "Spese personali",
        proprietario.id_utente
    )

    with pytest.raises(HTTPException) as errore:
        verifica_categoria(
            db,
            categoria.id_categoria,
            altro_utente.id_utente
        )

    assert errore.value.status_code == 403


def test_categoria_inesistente(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    with pytest.raises(HTTPException) as errore:
        verifica_categoria(
            db,
            999,
            utente.id_utente
        )

    assert errore.value.status_code == 404

# Test visualizzazione spese

def test_proprietario_visualizza_tutte_le_spese(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        categoria.id_categoria,
        "30.00"
    )

    risultato = get_spese_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    assert len(risultato) == 2


def test_collaboratore_visualizza_tutte_le_spese(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        categoria.id_categoria,
        "30.00"
    )

    risultato = get_spese_veicolo(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    assert len(risultato) == 2


def test_utente_senza_accesso_non_visualizza_spese(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)

    with pytest.raises(HTTPException) as errore:
        get_spese_veicolo(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente
        )

    assert errore.value.status_code == 404

# Test creazione spese tramite service

def test_proprietario_crea_spesa(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    dati = SpesaCreate(
        categoria_id=categoria.id_categoria,
        importo=Decimal("50.00"),
        data_spesa=date(2026, 12, 16),
        descrizione="Rifornimento"
    )

    risultato = crea_spesa(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati
    )

    assert risultato.id_spesa is not None
    assert risultato.veicolo_id == veicolo.id_veicolo
    assert risultato.utente_id == proprietario.id_utente
    assert risultato.importo == Decimal("50.00")
    assert risultato.descrizione == "Rifornimento"


def test_collaboratore_crea_spesa(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    dati = SpesaCreate(
        categoria_id=categoria.id_categoria,
        importo=Decimal("50.00"),
        data_spesa=date(2026, 12, 16)
    )

    risultato = crea_spesa(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        dati
    )

    assert risultato.utente_id == collaboratore.id_utente
    assert risultato.veicolo_id == veicolo.id_veicolo
    assert risultato.importo == Decimal("50.00")
    assert risultato.descrizione is None


def test_utente_senza_accesso_non_crea_spesa(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    dati = SpesaCreate(
        categoria_id=categoria.id_categoria,
        importo=Decimal("50.00"),
        data_spesa=date(2026, 12, 16)
    )

    with pytest.raises(HTTPException) as errore:
        crea_spesa(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente,
            dati
        )

    assert errore.value.status_code == 404


def test_non_si_puo_usare_categoria_di_altro_utente(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)

    categoria = crea_categoria(
        db,
        "Spese personali",
        proprietario.id_utente
    )

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    dati = SpesaCreate(
        categoria_id=categoria.id_categoria,
        importo=Decimal("20.00"),
        data_spesa=date(2026, 12, 16)
    )

    with pytest.raises(HTTPException) as errore:
        crea_spesa(
            db,
            veicolo.id_veicolo,
            collaboratore.id_utente,
            dati
        )

    assert errore.value.status_code == 403


def test_creazione_spesa_con_categoria_personalizzata_propria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)

    categoria = crea_categoria(
        db,
        "Spese personali",
        proprietario.id_utente
    )

    dati = SpesaCreate(
        categoria_id=categoria.id_categoria,
        importo=Decimal("45.00"),
        data_spesa=date(2026, 12, 16)
    )

    risultato = crea_spesa(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati
    )

    assert risultato.categoria_id == categoria.id_categoria


def test_proprietario_modifica_spesa_del_collaboratore(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        categoria.id_categoria,
        "30.00"
    )

    nuova_categoria = crea_categoria(
        db,
        "Manutenzione",
        proprietario.id_utente
    )

    dati = SpesaUpdate(
        categoria_id=nuova_categoria.id_categoria,
        importo=Decimal("75.00"),
        descrizione="Manutenzione ordinaria"
    )

    risultato = modifica_spesa(
        db,
        veicolo.id_veicolo,
        spesa.id_spesa,
        proprietario.id_utente,
        dati
    )

    assert risultato.categoria_id == nuova_categoria.id_categoria
    assert risultato.importo == Decimal("75.00")
    assert risultato.descrizione == "Manutenzione ordinaria"
    assert risultato.utente_id == collaboratore.id_utente


def test_collaboratore_modifica_propria_spesa(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)

    categoria = crea_categoria(db, "Carburante")
    nuova_categoria = crea_categoria(
        db,
        "Manutenzione",
        collaboratore.id_utente
    )

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        categoria.id_categoria,
        "30.00"
    )

    dati = SpesaUpdate(
        categoria_id=nuova_categoria.id_categoria,
        importo=Decimal("65.00"),
        descrizione="Manutenzione ordinaria"
    )

    risultato = modifica_spesa(
        db,
        veicolo.id_veicolo,
        spesa.id_spesa,
        collaboratore.id_utente,
        dati
    )

    assert risultato.categoria_id == nuova_categoria.id_categoria
    assert risultato.importo == Decimal("65.00")
    assert risultato.descrizione == "Manutenzione ordinaria"
    assert risultato.utente_id == collaboratore.id_utente


def test_collaboratore_non_modifica_spesa_del_proprietario(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    dati = SpesaUpdate(
        importo=Decimal("100.00")
    )

    with pytest.raises(HTTPException) as errore:
        modifica_spesa(
            db,
            veicolo.id_veicolo,
            spesa.id_spesa,
            collaboratore.id_utente,
            dati
        )

    assert errore.value.status_code == 403
    assert spesa.importo == Decimal("50.00")


def test_utente_senza_accesso_non_modifica_spesa(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    dati = SpesaUpdate(
        importo=Decimal("100.00")
    )

    with pytest.raises(HTTPException) as errore:
        modifica_spesa(
            db,
            veicolo.id_veicolo,
            spesa.id_spesa,
            altro_utente.id_utente,
            dati
        )

    assert errore.value.status_code == 404
    assert spesa.importo == Decimal("50.00")


def test_proprietario_elimina_spesa_del_collaboratore(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        categoria.id_categoria,
        "30.00"
    )

    spesa_id = spesa.id_spesa

    risultato = elimina_spesa(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        spesa_id
    )

    assert risultato is None
    assert db.get(Spesa, spesa_id) is None


def test_collaboratore_elimina_propria_spesa(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        categoria.id_categoria,
        "30.00"
    )

    spesa_id = spesa.id_spesa

    risultato = elimina_spesa(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        spesa_id
    )

    assert risultato is None
    assert db.get(Spesa, spesa_id) is None

def test_collaboratore_non_elimina_spesa_del_proprietario(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa

    db.commit()  # Conferma i dati preparatori del test.

    with pytest.raises(HTTPException) as errore:
        elimina_spesa(
            db,
            veicolo.id_veicolo,
            collaboratore.id_utente,
            spesa_id
        )

    assert errore.value.status_code == 403
    assert db.get(Spesa, spesa_id) is not None

def test_utente_senza_accesso_non_elimina_spesa(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa

    with pytest.raises(HTTPException) as errore:
        elimina_spesa(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente,
            spesa_id
        )

    assert errore.value.status_code == 404
    assert db.get(Spesa, spesa_id) is not None



def test_non_si_puo_eliminare_spesa_di_un_altro_veicolo(db):
    proprietario_a = crea_utente(db, "Mario", "mario@test.it")
    proprietario_b = crea_utente(db, "Luca", "luca@test.it")

    veicolo_a = crea_veicolo(db, proprietario_a.id_utente)
    veicolo_b = crea_veicolo(db, proprietario_b.id_utente)

    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo_b.id_veicolo,
        proprietario_b.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa

    with pytest.raises(HTTPException) as errore:
        elimina_spesa(
            db,
            veicolo_a.id_veicolo,
            proprietario_a.id_utente,
            spesa_id
        )

    assert errore.value.status_code == 404
    assert db.get(Spesa, spesa_id) is not None


def test_non_si_puo_eliminare_spesa_di_un_altro_veicolo(db):
    proprietario_a = crea_utente(db, "Mario", "mario@test.it")
    proprietario_b = crea_utente(db, "Luca", "luca@test.it")

    veicolo_a = crea_veicolo(db, proprietario_a.id_utente)
    veicolo_b = crea_veicolo(db, proprietario_b.id_utente)

    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo_b.id_veicolo,
        proprietario_b.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa

    with pytest.raises(HTTPException) as errore:
        elimina_spesa(
            db,
            veicolo_a.id_veicolo,
            proprietario_a.id_utente,
            spesa_id
        )

    assert errore.value.status_code == 404
    assert db.get(Spesa, spesa_id) is not None

def test_accesso_negato_condivisione_in_attesa(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo,
        stato="IN_ATTESA"
    )

    with pytest.raises(HTTPException) as errore:
        verifica_accesso_veicolo(
            db,
            veicolo.id_veicolo,
            collaboratore.id_utente
        )

    assert errore.value.status_code == 404

def test_accesso_negato_condivisione_revocata(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo,
        stato="REVOCATA"
    )

    with pytest.raises(HTTPException) as errore:
        verifica_accesso_veicolo(
            db,
            veicolo.id_veicolo,
            collaboratore.id_utente
        )

    assert errore.value.status_code == 404

def test_accesso_veicolo_inesistente(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    with pytest.raises(HTTPException) as errore:
        verifica_accesso_veicolo(
            db,
            veicolo_id=9999,
            utente_id=utente.id_utente
        )

    assert errore.value.status_code == 404

def test_modifica_spesa_inesistente(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = SpesaUpdate(importo=Decimal("75.00"))

    with pytest.raises(HTTPException) as errore:
        modifica_spesa(
            db,
            veicolo.id_veicolo,
            spesa_id=9999,
            utente_id=proprietario.id_utente,
            dati=dati
        )

    assert errore.value.status_code == 404

def test_elimina_spesa_inesistente(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    with pytest.raises(HTTPException) as errore:
        elimina_spesa(
            db,
            veicolo_id=veicolo.id_veicolo,
            utente_id=proprietario.id_utente,
            spesa_id=9999
        )

    assert errore.value.status_code == 404

def test_modifica_descrizione_a_none(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa

    dati = SpesaUpdate(descrizione=None)

    spesa_modificata = modifica_spesa(
        db,
        veicolo.id_veicolo,
        spesa_id,
        proprietario.id_utente,
        dati
    )

    assert spesa_modificata.descrizione is None

def test_modifica_solo_importo(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa
    data_originale = spesa.data_spesa
    descrizione_originale = spesa.descrizione

    dati = SpesaUpdate(importo=Decimal("75.00"))

    spesa_modificata = modifica_spesa(
        db,
        veicolo.id_veicolo,
        spesa_id,
        proprietario.id_utente,
        dati
    )

    assert spesa_modificata.importo == Decimal("75.00")
    assert spesa_modificata.data_spesa == data_originale
    assert spesa_modificata.descrizione == descrizione_originale

def test_modifica_solo_data(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa
    importo_originale = spesa.importo
    descrizione_originale = spesa.descrizione

    nuova_data = date(2026, 12, 17)
    dati = SpesaUpdate(data_spesa=nuova_data)

    spesa_modificata = modifica_spesa(
        db,
        veicolo.id_veicolo,
        spesa_id,
        proprietario.id_utente,
        dati
    )

    assert spesa_modificata.data_spesa == nuova_data
    assert spesa_modificata.importo == importo_originale
    assert spesa_modificata.descrizione == descrizione_originale

def test_modifica_solo_categoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    categoria_originale = crea_categoria(db, "Carburante")
    nuova_categoria = crea_categoria(db, "Manutenzione")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria_originale.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa
    importo_originale = spesa.importo
    data_originale = spesa.data_spesa

    dati = SpesaUpdate(categoria_id=nuova_categoria.id_categoria)

    spesa_modificata = modifica_spesa(
        db,
        veicolo.id_veicolo,
        spesa_id,
        proprietario.id_utente,
        dati
    )

    assert spesa_modificata.categoria_id == nuova_categoria.id_categoria
    assert spesa_modificata.importo == importo_originale
    assert spesa_modificata.data_spesa == data_originale

def test_collaboratore_non_puo_cambiare_categoria_con_quella_di_un_altro_utente(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    categoria_originale = crea_categoria(db, "Carburante")
    categoria_altrui = crea_categoria(
        db,
        "Manutenzione",
        utente_id=proprietario.id_utente
    )

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        categoria_originale.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa

    dati = SpesaUpdate(categoria_id=categoria_altrui.id_categoria)

    with pytest.raises(HTTPException) as errore:
        modifica_spesa(
            db,
            veicolo.id_veicolo,
            spesa_id,
            collaboratore.id_utente,
            dati
        )

    assert errore.value.status_code == 403

    spesa_verificata = db.get(Spesa, spesa_id)
    assert spesa_verificata.categoria_id == categoria_originale.id_categoria

def test_collaboratore_modifica_categoria_con_una_propria_categoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")

    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    categoria_originale = crea_categoria(db, "Carburante")
    categoria_propria = crea_categoria(
        db,
        "Manutenzione personale",
        utente_id=collaboratore.id_utente
    )

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        categoria_originale.id_categoria,
        "50.00"
    )

    dati = SpesaUpdate(categoria_id=categoria_propria.id_categoria)

    spesa_modificata = modifica_spesa(
        db,
        veicolo.id_veicolo,
        spesa.id_spesa,
        collaboratore.id_utente,
        dati
    )

    assert spesa_modificata.categoria_id == categoria_propria.id_categoria


def test_visualizzazione_spese_veicolo_inesistente(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    with pytest.raises(HTTPException) as errore:
        get_spese_veicolo(
            db,
            veicolo_id=9999,
            utente_id=utente.id_utente
        )

    assert errore.value.status_code == 404


def test_rollback_creazione_spesa(db, monkeypatch):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    dati = SpesaCreate(
        categoria_id=categoria.id_categoria,
        importo=Decimal("50.00"),
        data_spesa=date(2026, 12, 17),
        descrizione="Rifornimento"
    )

    def crea_e_fallisce(db, spesa):
        db.add(spesa)
        db.flush()
        raise RuntimeError("Errore simulato durante la creazione")

    monkeypatch.setattr(
        "app.services.spesa_service.spesa_repository.create",
        crea_e_fallisce
    )

    with pytest.raises(RuntimeError):
        crea_spesa(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati
        )

    spese = db.query(Spesa).filter_by(
        veicolo_id=veicolo.id_veicolo
    ).all()

    assert spese == []


def test_rollback_modifica_spesa(db, monkeypatch):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa

    db.commit()

    def modifica_e_fallisce(db, spesa, dati):
        for campo, valore in dati.items():
            setattr(spesa, campo, valore)

        db.flush()
        raise RuntimeError("Errore simulato durante la modifica")

    monkeypatch.setattr(
        "app.services.spesa_service.spesa_repository.update",
        modifica_e_fallisce
    )

    dati = SpesaUpdate(importo=Decimal("100.00"))

    with pytest.raises(RuntimeError):
        modifica_spesa(
            db,
            veicolo.id_veicolo,
            spesa_id,
            proprietario.id_utente,
            dati
        )

    db.expire_all()
    spesa_verificata = db.get(Spesa, spesa_id)

    assert spesa_verificata is not None
    assert spesa_verificata.importo == Decimal("50.00")


def test_rollback_eliminazione_spesa(db, monkeypatch):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)
    categoria = crea_categoria(db, "Carburante")

    spesa = inserisci_spesa_id(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        categoria.id_categoria,
        "50.00"
    )

    spesa_id = spesa.id_spesa

    db.commit()

    def elimina_e_fallisce(db, spesa):
        db.delete(spesa)
        db.flush()
        raise RuntimeError("Errore simulato durante l'eliminazione")

    monkeypatch.setattr(
        "app.services.spesa_service.spesa_repository.delete",
        elimina_e_fallisce
    )

    with pytest.raises(RuntimeError):
        elimina_spesa(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            spesa_id
        )

    db.expire_all()
    spesa_verificata = db.get(Spesa, spesa_id)

    assert spesa_verificata is not None