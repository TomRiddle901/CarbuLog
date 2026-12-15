import pytest

from fastapi import HTTPException

from app.services.spesa_service import verifica_accesso_veicolo
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione

def crea_utente(db, nome, email):
    utente = Utente(nome=nome, email=email, password_hash="hash_test")

    db.add(utente)
    db.flush()
    return Utente

def crea_veicolo(db, proprietario_id):
    veicolo = Veicolo(
        nome_personalizzato="Auto_test",
        marca="Fiat",
        modello="Panda",
        proprietario_id=proprietario_id
    )

    db.add(Veicolo)
    db.flush()
    return veicolo

def crea_condivisione(db, utente_id, veicolo_id, stato="ATTIVA"):
    condivisione = Condivisione(
        utente_id=utente_id,
        veicolo_id=veicolo_id,
        ruolo="COLLABORATORE",
        stato=stato,
        data_invito=__import__("datetime").datetime.now()
    )

    db.add(condivisione)
    df.flush()
    return condivisione