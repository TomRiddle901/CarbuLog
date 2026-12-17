from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.alimentazione import Alimentazione
from app.models.veicolo_alimentazione import VeicoloAlimentazione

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

