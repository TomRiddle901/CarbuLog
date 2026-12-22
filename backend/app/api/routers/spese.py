from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.utente import Utente
from app.schemas.spesa import (
    SpesaCreate,
    SpesaUpdate,
    SpesaResponse
)
from app.services import spesa_service

router = APIRouter(
    prefix="/api/veicoli/{veicolo_id}/spese",
    tags=["Spese"],
)

@router.get(
    "",
    response_model=list[SpesaResponse]
)
def get_spese(
        veicolo_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return spesa_service.get_spese_veicolo(
        db,
        veicolo_id,
        utente.id_utente
    )

@router.post(
    "",
    response_model=SpesaResponse,
    status_code=status.HTTP_201_CREATED
)
def crea_spesa(
        veicolo_id: int,
        dati: SpesaCreate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return spesa_service.crea_spesa(db, veicolo_id, utente.id_utente, dati,)

@router.patch(
    "/{spesa_id}",
    response_model=SpesaResponse
)
def modifica_spesa(
        veicolo_id: int,
        spesa_id: int,
        dati: SpesaUpdate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return spesa_service.modifica_spesa(db, veicolo_id, spesa_id, utente.id_utente, dati,)

@router.delete(
    "/{spesa_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def elimina_spesa(
    veicolo_id: int,
    spesa_id: int,
    db: Session = Depends(get_db),
    utente: Utente = Depends(get_current_user)
):
    spesa_service.elimina_spesa(
        db,
        veicolo_id,
        utente.id_utente,
        spesa_id,
    )