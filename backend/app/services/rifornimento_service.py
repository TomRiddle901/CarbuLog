from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.alimentazione import Alimentazione
from app.models.veicolo_alimentazione import VeicoloAlimentazione
from app.models.rifornimento import Rifornimento
from app.schemas.rifornimento import RifornimentoCreate
from app.repositories import rifornimento_repository
from app.repositories import rifornimento_repository

def verifica_accesso_veicolo(db: Session, veicolo_id: int, utente_id: int) -> Veicolo:
    veicolo = db.scalar(
        select(Veicolo).where(Veicolo.id_veicolo == veicolo_id)
    )

    if veicolo is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    # Il proprietario ha sempreaccesso al proprio veicolo
    if veicolo.proprietario_id == utente_id:
        return veicolo

    # Verifica che lìutente sia un collaboratore attivo
    condivisione = db.scalar(select(Condivisione).where(
        Condivisione.veicolo_id == veicolo_id,
        Condivisione.utente_id == utente_id,
        Condivisione.stato == "ATTIVA"
    ))

    if condivisione is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    return veicolo

def verifica_alimentazione(db: Session, veicolo_id: int, alimentazione_id: int) -> Alimentazione:
    alimentazione = db.scalar(select(Alimentazione).where(
        Alimentazione.id_alimentazione == alimentazione_id
    ))

    if alimentazione is None:
        raise HTTPException(
            status_code=404,
            detail="Alimentazione non trovata"
        )

    associazione = db.scalar(select(VeicoloAlimentazione).where(
        VeicoloAlimentazione.veicolo_id == veicolo_id,
        VeicoloAlimentazione.alimentazione_id == alimentazione_id
    ))

    if associazione is None:
        raise HTTPException(
            status_code=400,
            detail="Alimentazione non associata al veicolo"
        )

    return alimentazione

def get_rifornimenti_veicolo(db: Session, veicolo_id: int, utente_id: int):
    verifica_accesso_veicolo(db, veicolo_id, utente_id)

    return rifornimento_repository.get_by_veicolo(db, veicolo_id)

def calcola_prezzo_unitario(importo_totale: Decimal, quantita: Decimal) -> Decimal:
    if quantita == 0:
        raise HTTPException(
            status_code=422,
            detail="Impossibile calcolare prezzo unitario con quantità 0"
        )

    return (importo_totale / quantita).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)