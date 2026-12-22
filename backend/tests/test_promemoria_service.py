import pytest

from datetime import date, datetime

from fastapi import HTTPException

from app.services.promemoria_service import (
    verifica_accesso_veicolo,
    get_promemoria_veicolo,
    crea_promemoria,
    modifica_promemoria,
    elimina_promemoria
)

from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.promemoria import Promemoria

from app.schemas.promemoria import PromemoriaCreate, PromemoriaUpdate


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


def inserisci_promemoria(
    db,
    veicolo_id,
    utente_id,
    titolo="Scadenza tagliando",
    descrizione="Promemoria di test",
    data_scadenza=date(2027, 12, 16),
    chilometraggio_scadenza=65000,
    stato="ATTIVO"
):
    promemoria = Promemoria(
        veicolo_id=veicolo_id,
        utente_id=utente_id,
        titolo=titolo,
        descrizione=descrizione,
        data_scadenza=data_scadenza,
        chilometraggio_scadenza=chilometraggio_scadenza,
        stato=stato
    )

    db.add(promemoria)
    db.flush()

    return promemoria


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


@pytest.mark.parametrize("stato", ["IN_ATTESA", "REVOCATA"])
def test_accesso_negato_condivisione_non_attiva(db, stato):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo,
        stato=stato
    )

    with pytest.raises(HTTPException) as errore:
        verifica_accesso_veicolo(
            db,
            veicolo.id_veicolo,
            collaboratore.id_utente
        )

    assert errore.value.status_code == 404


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


def test_accesso_veicolo_inesistente(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    with pytest.raises(HTTPException) as errore:
        verifica_accesso_veicolo(
            db,
            veicolo_id=9999,
            utente_id=utente.id_utente
        )

    assert errore.value.status_code == 404


# Test visualizzazione promemoria

def test_proprietario_visualizza_tutti_i_promemoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        titolo="Scadenza assicurazione"
    )

    risultato = get_promemoria_veicolo(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    assert len(risultato) == 2


def test_collaboratore_visualizza_tutti_i_promemoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        titolo="Scadenza assicurazione"
    )

    risultato = get_promemoria_veicolo(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    assert len(risultato) == 2


def test_utente_senza_accesso_non_visualizza_promemoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    with pytest.raises(HTTPException) as errore:
        get_promemoria_veicolo(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente
        )

    assert errore.value.status_code == 404


def test_visualizzazione_promemoria_veicolo_inesistente(db):
    utente = crea_utente(db, "Mario", "mario@test.it")

    with pytest.raises(HTTPException) as errore:
        get_promemoria_veicolo(
            db,
            veicolo_id=9999,
            utente_id=utente.id_utente
        )

    assert errore.value.status_code == 404


# Test creazione promemoria

def test_proprietario_crea_promemoria_con_stato_attivo_predefinito(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = PromemoriaCreate(
        titolo="Scadenza tagliando",
        descrizione="Effettuare il tagliando",
        data_scadenza=date(2027, 12, 16)
    )

    risultato = crea_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati
    )

    assert risultato.id_promemoria is not None
    assert risultato.veicolo_id == veicolo.id_veicolo
    assert risultato.utente_id == proprietario.id_utente
    assert risultato.titolo == "Scadenza tagliando"
    assert risultato.stato == "ATTIVO"
    assert risultato.chilometraggio_scadenza is None


def test_collaboratore_crea_promemoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    dati = PromemoriaCreate(
        titolo="Controllo pneumatici",
        chilometraggio_scadenza=70000
    )

    risultato = crea_promemoria(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente,
        dati
    )

    assert risultato.utente_id == collaboratore.id_utente
    assert risultato.stato == "ATTIVO"
    assert risultato.data_scadenza is None
    assert risultato.chilometraggio_scadenza == 70000


def test_utente_senza_accesso_non_crea_promemoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = PromemoriaCreate(
        titolo="Scadenza tagliando",
        data_scadenza=date(2027, 12, 16)
    )

    with pytest.raises(HTTPException) as errore:
        crea_promemoria(
            db,
            veicolo.id_veicolo,
            altro_utente.id_utente,
            dati
        )

    assert errore.value.status_code == 404


def test_creazione_promemoria_normalizza_testo(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = PromemoriaCreate(
        titolo="  Scadenza tagliando  ",
        descrizione="  Effettuare il tagliando  ",
        data_scadenza=date(2027, 12, 16)
    )

    risultato = crea_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente,
        dati
    )

    assert risultato.titolo == "Scadenza tagliando"
    assert risultato.descrizione == "Effettuare il tagliando"


def test_creazione_promemoria_rifiuta_titolo_solo_spazi(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = PromemoriaCreate(
        titolo="   ",
        data_scadenza=date(2027, 12, 16)
    )

    with pytest.raises(HTTPException) as errore:
        crea_promemoria(
            db,
            veicolo.id_veicolo,
            proprietario.id_utente,
            dati
        )

    assert errore.value.status_code == 422


def test_creazione_promemoria_senza_scadenze_rifiutata_dallo_schema():
    with pytest.raises(ValueError):
        PromemoriaCreate(titolo="Scadenza tagliando")


# Test modifica promemoria

def test_proprietario_modifica_promemoria_del_collaboratore(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    dati = PromemoriaUpdate(
        titolo="Nuova scadenza tagliando",
        stato="COMPLETATO"
    )

    risultato = modifica_promemoria(
        db,
        veicolo.id_veicolo,
        promemoria.id_promemoria,
        proprietario.id_utente,
        dati
    )

    assert risultato.titolo == "Nuova scadenza tagliando"
    assert risultato.stato == "COMPLETATO"
    assert risultato.utente_id == collaboratore.id_utente


def test_collaboratore_modifica_proprio_promemoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    dati = PromemoriaUpdate(
        stato="COMPLETATO"
    )

    risultato = modifica_promemoria(
        db,
        veicolo.id_veicolo,
        promemoria.id_promemoria,
        collaboratore.id_utente,
        dati
    )

    assert risultato.stato == "COMPLETATO"
    assert risultato.utente_id == collaboratore.id_utente


def test_collaboratore_non_modifica_promemoria_altrui(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    dati = PromemoriaUpdate(stato="COMPLETATO")

    with pytest.raises(HTTPException) as errore:
        modifica_promemoria(
            db,
            veicolo.id_veicolo,
            promemoria.id_promemoria,
            collaboratore.id_utente,
            dati
        )

    assert errore.value.status_code == 403
    assert promemoria.stato == "ATTIVO"


def test_utente_senza_accesso_non_modifica_promemoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    dati = PromemoriaUpdate(stato="COMPLETATO")

    with pytest.raises(HTTPException) as errore:
        modifica_promemoria(
            db,
            veicolo.id_veicolo,
            promemoria.id_promemoria,
            altro_utente.id_utente,
            dati
        )

    assert errore.value.status_code == 404
    assert promemoria.stato == "ATTIVO"


def test_modifica_promemoria_inesistente(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    dati = PromemoriaUpdate(stato="COMPLETATO")

    with pytest.raises(HTTPException) as errore:
        modifica_promemoria(
            db,
            veicolo.id_veicolo,
            promemoria_id=9999,
            utente_id=proprietario.id_utente,
            dati=dati
        )

    assert errore.value.status_code == 404


def test_non_si_puo_modificare_promemoria_di_un_altro_veicolo(db):
    proprietario_a = crea_utente(db, "Mario", "mario@test.it")
    proprietario_b = crea_utente(db, "Luca", "luca@test.it")

    veicolo_a = crea_veicolo(db, proprietario_a.id_utente)
    veicolo_b = crea_veicolo(db, proprietario_b.id_utente)

    promemoria = inserisci_promemoria(
        db,
        veicolo_b.id_veicolo,
        proprietario_b.id_utente
    )

    dati = PromemoriaUpdate(stato="COMPLETATO")

    with pytest.raises(HTTPException) as errore:
        modifica_promemoria(
            db,
            veicolo_a.id_veicolo,
            promemoria.id_promemoria,
            proprietario_a.id_utente,
            dati
        )

    assert errore.value.status_code == 404


# Test validazione scadenze

def test_modifica_data_mantenendo_scadenza_chilometrica(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    dati = PromemoriaUpdate(data_scadenza=None)

    risultato = modifica_promemoria(
        db,
        veicolo.id_veicolo,
        promemoria.id_promemoria,
        proprietario.id_utente,
        dati
    )

    assert risultato.data_scadenza is None
    assert risultato.chilometraggio_scadenza == 65000


def test_modifica_chilometraggio_mantenendo_scadenza_data(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    dati = PromemoriaUpdate(chilometraggio_scadenza=None)

    risultato = modifica_promemoria(
        db,
        veicolo.id_veicolo,
        promemoria.id_promemoria,
        proprietario.id_utente,
        dati
    )

    assert risultato.data_scadenza == date(2027, 12, 16)
    assert risultato.chilometraggio_scadenza is None


def test_non_si_possono_rimuovere_entrambi_i_tipi_di_scadenza(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    dati = PromemoriaUpdate(
        data_scadenza=None,
        chilometraggio_scadenza=None
    )

    with pytest.raises(HTTPException) as errore:
        modifica_promemoria(
            db,
            veicolo.id_veicolo,
            promemoria.id_promemoria,
            proprietario.id_utente,
            dati
        )

    assert errore.value.status_code == 422
    assert promemoria.data_scadenza == date(2027, 12, 16)
    assert promemoria.chilometraggio_scadenza == 65000


def test_non_si_puo_impostare_una_scadenza_chilometrica_negativa():
    with pytest.raises(ValueError):
        PromemoriaUpdate(chilometraggio_scadenza=-1)


def test_non_si_puo_impostare_uno_stato_non_valido():
    with pytest.raises(ValueError):
        PromemoriaUpdate(stato="ATTIVA")


# Test eliminazione promemoria

def test_proprietario_elimina_promemoria_del_collaboratore(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    elimina_promemoria(
        db,
        veicolo.id_veicolo,
        promemoria.id_promemoria,
        proprietario.id_utente
    )

    assert db.get(Promemoria, promemoria.id_promemoria) is None


def test_collaboratore_elimina_proprio_promemoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        collaboratore.id_utente
    )

    elimina_promemoria(
        db,
        veicolo.id_veicolo,
        promemoria.id_promemoria,
        collaboratore.id_utente
    )

    assert db.get(Promemoria, promemoria.id_promemoria) is None


def test_collaboratore_non_elimina_promemoria_altrui(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    collaboratore = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    crea_condivisione(
        db,
        collaboratore.id_utente,
        veicolo.id_veicolo
    )

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    with pytest.raises(HTTPException) as errore:
        elimina_promemoria(
            db,
            veicolo.id_veicolo,
            promemoria.id_promemoria,
            collaboratore.id_utente
        )

    assert errore.value.status_code == 403
    assert db.get(Promemoria, promemoria.id_promemoria) is not None


def test_utente_senza_accesso_non_elimina_promemoria(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    altro_utente = crea_utente(db, "Luca", "luca@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    promemoria = inserisci_promemoria(
        db,
        veicolo.id_veicolo,
        proprietario.id_utente
    )

    with pytest.raises(HTTPException) as errore:
        elimina_promemoria(
            db,
            veicolo.id_veicolo,
            promemoria.id_promemoria,
            altro_utente.id_utente
        )

    assert errore.value.status_code == 404
    assert db.get(Promemoria, promemoria.id_promemoria) is not None


def test_eliminazione_promemoria_inesistente(db):
    proprietario = crea_utente(db, "Mario", "mario@test.it")
    veicolo = crea_veicolo(db, proprietario.id_utente)

    with pytest.raises(HTTPException) as errore:
        elimina_promemoria(
            db,
            veicolo.id_veicolo,
            promemoria_id=9999,
            utente_id=proprietario.id_utente
        )

    assert errore.value.status_code == 404