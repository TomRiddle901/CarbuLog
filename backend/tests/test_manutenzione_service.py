import pytest

from datetime import date, datetime
from decimal import Decimal

from fastapi import HTTPException

from app.services.manutenzione_service import (
    verifica_accesso_veicolo,
    get_manutenzioni_veicolo,
    crea_manutenzione,
    modifica_manutenzione,
    elimina_manutenzione
)

from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.manutenzione import Manutenzione

from app.schemas.manutenzione import ManutenzioneCreate, ManutenzioneUpdate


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


def inserisci_manutenzione(
    db,
    veicolo_id,
    utente_id,
    tipo="Tagliando",
    descrizione="Manutenzione di test"
):
    manutenzione = Manutenzione(
        veicolo_id=veicolo_id,
        utente_id=utente_id,
        tipo=tipo,
        descrizione=descrizione,
        data_intervento=date(2026, 12, 16),
        chilometraggio=50000,
        costo=Decimal("150.00"),
        prossima_scadenza=date(2027, 12, 16),
        prossimo_chilometraggio=65000
    )

    db.add(manutenzione)
    db.flush()

    return manutenzione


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
        veicolo.id_veicolo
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


# Test visualizzazione manutenzioni

def test_proprietario_visualizza_tutte_le_manutenzioni(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        tipo="Cambio pneumatici"
    )

    risultato = get_manutenzioni_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    assert len(risultato) == 2


def test_collaboratore_visualizza_tutte_le_manutenzioni(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        tipo="Cambio pneumatici"
    )

    risultato = get_manutenzioni_veicolo(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    assert len(risultato) == 2


def test_utente_senza_accesso_non_visualizza_manutenzioni(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    with pytest.raises(HTTPException) as errore:
        get_manutenzioni_veicolo(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente
        )

    assert errore.value.status_code == 404


def test_visualizzazione_manutenzioni_veicolo_inesistente(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    with pytest.raises(HTTPException) as errore:
        get_manutenzioni_veicolo(
            db,
            veicolo_id=9999,
            utente_id=utente.id_utente
        )

    assert errore.value.status_code == 404


# Test creazione manutenzioni

def test_proprietario_crea_manutenzione(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = ManutenzioneCreate(
        tipo="Tagliando",
        descrizione="Tagliando completo",
        data_intervento=date(2026, 12, 16),
        chilometraggio=50000,
        costo=Decimal("150.00"),
        prossima_scadenza=date(2027, 12, 16),
        prossimo_chilometraggio=65000
    )

    risultato = crea_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati
    )

    assert risultato.id_manutenzione is not None
    assert risultato.veicolo_id == veicolo.id_veicolo
    assert risultato.utente_id == proprietario.id_utente
    assert risultato.tipo == "Tagliando"
    assert risultato.costo == Decimal("150.00")
    assert risultato.prossimo_chilometraggio == 65000


def test_collaboratore_crea_manutenzione(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    dati = ManutenzioneCreate(
        tipo="Cambio pneumatici",
        descrizione="Sostituzione pneumatici anteriori",
        data_intervento=date(2026, 12, 16)
    )

    risultato = crea_manutenzione(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        dati
    )

    assert risultato.utente_id == collaboratore.id_utente
    assert risultato.veicolo_id == veicolo.id_veicolo
    assert risultato.costo is None
    assert risultato.prossima_scadenza is None
    assert risultato.prossimo_chilometraggio is None


def test_utente_senza_accesso_non_crea_manutenzione(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = ManutenzioneCreate(
        tipo="Tagliando",
        descrizione="Tagliando completo",
        data_intervento=date(2026, 12, 16)
    )

    with pytest.raises(HTTPException) as errore:
        crea_manutenzione(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente,
            dati
        )

    assert errore.value.status_code == 404


def test_creazione_manutenzione_normalizza_testo(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = ManutenzioneCreate(
        tipo="  Tagliando  ",
        descrizione="  Tagliando completo  ",
        data_intervento=date(2026, 12, 16)
    )

    risultato = crea_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati
    )

    assert risultato.tipo == "Tagliando"
    assert risultato.descrizione == "Tagliando completo"


# Test modifica manutenzioni

def test_proprietario_modifica_manutenzione_del_collaboratore(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    dati = ManutenzioneUpdate(
        costo=Decimal("200.00"),
        descrizione="Tagliando completo e controlli"
    )

    risultato = modifica_manutenzione(
        db,
        veicolo.id_veicolo,
        manutenzione.id_manutenzione,
        proprietario.id_utente,
        dati
    )

    assert risultato.costo == Decimal("200.00")
    assert risultato.descrizione == "Tagliando completo e controlli"
    assert risultato.utente_id == collaboratore.id_utente


def test_collaboratore_modifica_propria_manutenzione(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    dati = ManutenzioneUpdate(
        costo=Decimal("180.00")
    )

    risultato = modifica_manutenzione(
        db,
        veicolo.id_veicolo,
        manutenzione.id_manutenzione,
        collaboratore.id_utente,
        dati
    )

    assert risultato.costo == Decimal("180.00")
    assert risultato.utente_id == collaboratore.id_utente


def test_collaboratore_non_modifica_manutenzione_altrui(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    dati = ManutenzioneUpdate(
        costo=Decimal("300.00")
    )

    with pytest.raises(HTTPException) as errore:
        modifica_manutenzione(
            db,
            veicolo.id_veicolo,
            manutenzione.id_manutenzione,
            collaboratore.id_utente,
            dati
        )

    assert errore.value.status_code == 403
    assert manutenzione.costo == Decimal("150.00")


def test_utente_senza_accesso_non_modifica_manutenzione(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    dati = ManutenzioneUpdate(
        costo=Decimal("300.00")
    )

    with pytest.raises(HTTPException) as errore:
        modifica_manutenzione(
            db,
            veicolo.id_veicolo,
            manutenzione.id_manutenzione,
            altro_utente.id_utente,
            dati
        )

    assert errore.value.status_code == 404
    assert manutenzione.costo == Decimal("150.00")


def test_modifica_manutenzione_inesistente(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = ManutenzioneUpdate(
        costo=Decimal("200.00")
    )

    with pytest.raises(HTTPException) as errore:
        modifica_manutenzione(
            db,
            veicolo.id_veicolo,
            manutenzione_id=9999,
            utente_id=proprietario.id_utente,
            dati=dati
        )

    assert errore.value.status_code == 404


def test_non_si_puo_modificare_manutenzione_di_un_altro_veicolo(db):
    proprietario_a = crea_utente(db, "Mario", "mario@test.it")
    proprietario_b = crea_utente(db, "Luca", "luca@test.it")

    veicolo_a = crea_veicolo(db, proprietario_a.id_utente)
    veicolo_b = crea_veicolo(db, proprietario_b.id_utente)

    manutenzione = inserisci_manutenzione(
        db,
        veicolo_b.id_veicolo,
        proprietario_b.id_utente
    )

    dati = ManutenzioneUpdate(
        costo=Decimal("300.00")
    )

    with pytest.raises(HTTPException) as errore:
        modifica_manutenzione(
            db,
            veicolo_a.id_veicolo,
            manutenzione.id_manutenzione,
            proprietario_a.id_utente,
            dati
        )

    assert errore.value.status_code == 404
    assert manutenzione.costo == Decimal("150.00")


def test_modifica_solo_prossima_scadenza(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    nuova_scadenza = date(2028, 1, 15)

    dati = ManutenzioneUpdate(
        prossima_scadenza=nuova_scadenza
    )

    risultato = modifica_manutenzione(
        db,
        veicolo.id_veicolo,
        manutenzione.id_manutenzione,
        proprietario.id_utente,
        dati
    )

    assert risultato.prossima_scadenza == nuova_scadenza
    assert risultato.prossimo_chilometraggio == 65000


def test_modifica_solo_prossimo_chilometraggio(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    dati = ManutenzioneUpdate(
        prossimo_chilometraggio=70000
    )

    risultato = modifica_manutenzione(
        db,
        veicolo.id_veicolo,
        manutenzione.id_manutenzione,
        proprietario.id_utente,
        dati
    )

    assert risultato.prossimo_chilometraggio == 70000
    assert risultato.prossima_scadenza == date(2027, 12, 16)


# Test eliminazione manutenzioni

def test_proprietario_elimina_manutenzione_del_collaboratore(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    manutenzione_id = manutenzione.id_manutenzione

    risultato = elimina_manutenzione(
        db,
        veicolo.id_veicolo,
        manutenzione_id,
        proprietario.id_utente
    )

    assert risultato is None
    assert db.get(Manutenzione, manutenzione_id) is None


def test_collaboratore_elimina_propria_manutenzione(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    manutenzione_id = manutenzione.id_manutenzione

    risultato = elimina_manutenzione(
        db,
        veicolo.id_veicolo,
        manutenzione_id,
        collaboratore.id_utente
    )

    assert risultato is None
    assert db.get(Manutenzione, manutenzione_id) is None


def test_collaboratore_non_elimina_manutenzione_altrui(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    manutenzione_id = manutenzione.id_manutenzione

    db.commit()

    with pytest.raises(HTTPException) as errore:
        elimina_manutenzione(
            db,
            veicolo.id_veicolo,
            manutenzione_id,
            collaboratore.id_utente
        )

    assert errore.value.status_code == 403
    assert db.get(Manutenzione, manutenzione_id) is not None


def test_utente_senza_accesso_non_elimina_manutenzione(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    manutenzione_id = manutenzione.id_manutenzione

    db.commit()

    with pytest.raises(HTTPException) as errore:
        elimina_manutenzione(
            db,
            veicolo.id_veicolo,
            manutenzione_id,
            altro_utente.id_utente
        )

    assert errore.value.status_code == 404
    assert db.get(Manutenzione, manutenzione_id) is not None


def test_elimina_manutenzione_inesistente(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    with pytest.raises(HTTPException) as errore:
        elimina_manutenzione(
            db,
            veicolo_id=veicolo.id_veicolo,
            manutenzione_id=9999,
            utente_id=proprietario.id_utente
        )

    assert errore.value.status_code == 404


# Test rollback

def test_rollback_creazione_manutenzione(db, monkeypatch):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = ManutenzioneCreate(
        tipo="Tagliando",
        descrizione="Tagliando completo",
        data_intervento=date(2026, 12, 16)
    )

    def crea_e_fallisce(db, manutenzione):
        db.add(manutenzione)
        db.flush()
        raise RuntimeError("Errore simulato durante la creazione")

    monkeypatch.setattr(
        "app.services.manutenzione_service.manutenzione_repository.create",
        crea_e_fallisce
    )

    with pytest.raises(RuntimeError):
        crea_manutenzione(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati
        )

    manutenzioni = db.query(Manutenzione).filter_by(
        veicolo_id=veicolo.id_veicolo
    ).all()

    assert manutenzioni == []


def test_rollback_modifica_manutenzione(db, monkeypatch):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    manutenzione_id = manutenzione.id_manutenzione

    db.commit()

    def modifica_e_fallisce(db, manutenzione, dati):
        for campo, valore in dati.items():
            setattr(manutenzione, campo, valore)

        db.flush()
        raise RuntimeError("Errore simulato durante la modifica")

    monkeypatch.setattr(
        "app.services.manutenzione_service.manutenzione_repository.update",
        modifica_e_fallisce
    )

    dati = ManutenzioneUpdate(
        costo=Decimal("300.00")
    )

    with pytest.raises(RuntimeError):
        modifica_manutenzione(
            db,
            veicolo.id_veicolo,
            manutenzione_id,
            proprietario.id_utente,
            dati
        )

    db.expire_all()
    manutenzione_verificata = db.get(Manutenzione, manutenzione_id)

    assert manutenzione_verificata is not None
    assert manutenzione_verificata.costo == Decimal("150.00")


def test_rollback_eliminazione_manutenzione(db, monkeypatch):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    manutenzione = inserisci_manutenzione(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    manutenzione_id = manutenzione.id_manutenzione

    db.commit()

    def elimina_e_fallisce(db, manutenzione):
        db.delete(manutenzione)
        db.flush()
        raise RuntimeError("Errore simulato durante l'eliminazione")

    monkeypatch.setattr(
        "app.services.manutenzione_service.manutenzione_repository.delete",
        elimina_e_fallisce
    )

    with pytest.raises(RuntimeError):
        elimina_manutenzione(
            db,
            veicolo.id_veicolo,
            manutenzione_id,
            proprietario.id_utente
        )

    db.expire_all()
    manutenzione_verificata = db.get(Manutenzione, manutenzione_id)

    assert manutenzione_verificata is not None