
from datetime import datetime
from decimal import Decimal

from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.alimentazione import Alimentazione
from app.models.rifornimento import Rifornimento

from app.repositories import rifornimento_repository


def crea_dati_base(db):
    utente = Utente(
        nome="Mario Rossi",
        email="mario@example.com",
        password_hash="hash_test"
    )
    db.add(utente)
    db.flush()

    veicolo = Veicolo(
        proprietario_id=utente.id_utente,
        nome_personalizzato="Auto test",
        marca="Fiat",
        modello="Panda"
    )
    db.add(veicolo)
    db.flush()

    alimentazione = Alimentazione(
        nome="Benzina test",
        unita_predefinita="L"
    )
    db.add(alimentazione)
    db.flush()

    return utente, veicolo, alimentazione


def crea_rifornimento(
    db,
    veicolo,
    utente,
    alimentazione,
    data_ora=None,
    importo="40.00",
    chilometraggio=50000
):
    rifornimento = Rifornimento(
        veicolo_id=veicolo.id_veicolo,
        created_by=utente.id_utente,
        data_ora=data_ora or datetime(2026, 12, 17, 10, 30),
        tipo_alimentazione=alimentazione.id_alimentazione,
        importo_totale=Decimal(importo),
        chilometraggio=chilometraggio,
        completamento="COMPLETO"
    )

    db.add(rifornimento)
    db.flush()

    return rifornimento


# --------------------------------------------------
# GET BY ID
# --------------------------------------------------

def test_get_by_id_rifornimento_esistente(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        utente,
        alimentazione
    )

    risultato = rifornimento_repository.get_by_id(
        db,
        rifornimento.id_rifornimento
    )

    assert risultato is not None
    assert risultato.id_rifornimento == rifornimento.id_rifornimento


def test_get_by_id_rifornimento_inesistente(db):
    risultato = rifornimento_repository.get_by_id(db, 999)

    assert risultato is None


# --------------------------------------------------
# GET BY VEICOLO
# --------------------------------------------------

def test_get_by_veicolo_restituisce_tutti_i_rifornimenti(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    crea_rifornimento(db, veicolo, utente, alimentazione)
    crea_rifornimento(
        db,
        veicolo,
        utente,
        alimentazione,
        data_ora=datetime(2026, 12, 16, 10, 30)
    )

    risultati = rifornimento_repository.get_by_veicolo(
        db,
        veicolo.id_veicolo
    )

    assert len(risultati) == 2


def test_get_by_veicolo_ordina_per_data_decrescente(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    rifornimento_vecchio = crea_rifornimento(
        db,
        veicolo,
        utente,
        alimentazione,
        data_ora=datetime(2026, 12, 15, 10, 30)
    )

    rifornimento_recente = crea_rifornimento(
        db,
        veicolo,
        utente,
        alimentazione,
        data_ora=datetime(2026, 12, 17, 10, 30)
    )

    risultati = rifornimento_repository.get_by_veicolo(
        db,
        veicolo.id_veicolo
    )

    assert risultati[0].id_rifornimento == rifornimento_recente.id_rifornimento
    assert risultati[1].id_rifornimento == rifornimento_vecchio.id_rifornimento


def test_get_by_veicolo_non_restituisce_rifornimenti_di_altri_veicoli(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    altro_veicolo = Veicolo(
        proprietario_id=utente.id_utente,
        nome_personalizzato="Seconda auto",
        marca="Toyota",
        modello="Yaris"
    )
    db.add(altro_veicolo)
    db.flush()

    crea_rifornimento(db, veicolo, utente, alimentazione)
    crea_rifornimento(db, altro_veicolo, utente, alimentazione)

    risultati = rifornimento_repository.get_by_veicolo(
        db,
        veicolo.id_veicolo
    )

    assert len(risultati) == 1
    assert risultati[0].veicolo_id == veicolo.id_veicolo


def test_get_by_veicolo_senza_rifornimenti(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    risultati = rifornimento_repository.get_by_veicolo(
        db,
        veicolo.id_veicolo
    )

    assert risultati == []


# --------------------------------------------------
# GET BY VEICOLO AND ID
# --------------------------------------------------

def test_get_by_veicolo_and_id_rifornimento_esistente(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        utente,
        alimentazione
    )

    risultato = rifornimento_repository.get_by_veicolo_and_id(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento
    )

    assert risultato is not None
    assert risultato.id_rifornimento == rifornimento.id_rifornimento


def test_get_by_veicolo_and_id_rifornimento_di_altro_veicolo(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    altro_veicolo = Veicolo(
        proprietario_id=utente.id_utente,
        nome_personalizzato="Seconda auto",
        marca="Toyota",
        modello="Yaris"
    )
    db.add(altro_veicolo)
    db.flush()

    rifornimento = crea_rifornimento(
        db,
        altro_veicolo,
        utente,
        alimentazione
    )

    risultato = rifornimento_repository.get_by_veicolo_and_id(
        db,
        veicolo.id_veicolo,
        rifornimento.id_rifornimento
    )

    assert risultato is None


def test_get_by_veicolo_and_id_rifornimento_inesistente(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    risultato = rifornimento_repository.get_by_veicolo_and_id(
        db,
        veicolo.id_veicolo,
        999
    )

    assert risultato is None


# --------------------------------------------------
# CREATE
# --------------------------------------------------

def test_create_rifornimento(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    rifornimento = Rifornimento(
        veicolo_id=veicolo.id_veicolo,
        created_by=utente.id_utente,
        data_ora=datetime(2026, 12, 17, 10, 30),
        tipo_alimentazione=alimentazione.id_alimentazione,
        importo_totale=Decimal("40.00"),
        chilometraggio=50000,
        completamento="COMPLETO"
    )

    risultato = rifornimento_repository.create(db, rifornimento)

    assert risultato.id_rifornimento is not None
    assert risultato.veicolo_id == veicolo.id_veicolo
    assert risultato.importo_totale == Decimal("40.00")


# --------------------------------------------------
# UPDATE
# --------------------------------------------------

def test_update_rifornimento(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        utente,
        alimentazione
    )

    risultato = rifornimento_repository.update(
        db,
        rifornimento,
        {
            "importo_totale": Decimal("50.00"),
            "chilometraggio": 51000
        }
    )

    assert risultato.importo_totale == Decimal("50.00")
    assert risultato.chilometraggio == 51000


def test_update_rifornimento_solo_con_i_campi_ricevuti(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        utente,
        alimentazione,
        importo="40.00",
        chilometraggio=50000
    )

    rifornimento_repository.update(
        db,
        rifornimento,
        {"importo_totale": Decimal("60.00")}
    )

    assert rifornimento.importo_totale == Decimal("60.00")
    assert rifornimento.chilometraggio == 50000


# --------------------------------------------------
# DELETE
# --------------------------------------------------

def test_delete_rifornimento(db):
    utente, veicolo, alimentazione = crea_dati_base(db)

    rifornimento = crea_rifornimento(
        db,
        veicolo,
        utente,
        alimentazione
    )

    rifornimento_id = rifornimento.id_rifornimento

    rifornimento_repository.delete(db, rifornimento)

    risultato = rifornimento_repository.get_by_id(
        db,
        rifornimento_id
    )

    assert risultato is None