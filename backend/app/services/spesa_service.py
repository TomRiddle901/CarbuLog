from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.spesa import Spesa
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.categoria_spesa import CategoriaSpesa
from app.repositories import spesa_repository

def verifica_accesso_veicolo(db: Session, veicolo_id: int, utente_id: int) -> Veicolo:
    veicolo = db.scalar(select(Veicolo).where(Veicolo.id_veicolo == veicolo_id))

    if veicolo is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    # Il proprietario ha sempre accesso a proprio veicolo
    if veicolo.proprietario_id == utente_id:
        return veicolo

    # Verifica che l'utente sia un collaboratore attivo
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

def verifica_categoria(db: Session, categoria_id: int, utente_id: int) -> CategoriaSpesa:
    categoria = db.scalar(select(CategoriaSpesa).where(CategoriaSpesa.id_categoria == categoria_id))

    if categoria is None:
        raise HTTPException(
            status_code=404,
            detail="Categoria non trovata"
        )

    if categoria.utente_id is not None and categoria.utente_id != utente_id:
        raise HTTPException(
            status_code=403,
            detail="Non puoi utilizzare questa categoria"
        )

    return categoria

def get_spese_veicolo(db: Session, veicolo_id: int, utente_id: int) -> list[Spesa]:
    verifica_accesso_veicolo(db, veicolo_id, utente_id)

    return spesa_repository.get_by_veicolo(db, veicolo_id)