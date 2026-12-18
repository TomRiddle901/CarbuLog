from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.utente import Utente
from app.schemas.rifornimento import (
    RifornimentoCreate,
    RifornimentoUpdate,
    RifornimentoResponse
)
from app.services import rifornimento_service

router = APIRouter(
    prefix="/api/veicoli/{veicolo_id}/rifornimenti",
    tags=["Rifornimenti"]
)

@router.get(
    "",
    response_model=list[RifornimentoResponse]
)
def get_rifornimenti(
        veicolo_id: int,
        db: Session = Depends(get_db()),
        utente: Utente = Depends(get_current_user),
):
    return rifornimento_service.get_rifornimenti_veicolo(db, veicolo_id, utente.id_utente)

@router.post(
    "",
    response_model=RifornimentoResponse,
    status_code=status.HTTP_201_CREATED
)
def crea_rifornimento(
        veicolo_id: int,
        dati: RifornimentoCreate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return rifornimento_service.crea_rifornimento(
        db,
        veicolo_id,
        utente.id_utente,
        dati,
    )

@router.patch(
    "/{rifornimento_id}",
    response_model=RifornimentoResponse
)
def modifica_rifornimento(
        veicolo_id: int,
        rifornimento_id: int,
        dati: RifornimentoUpdate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user),
):
    return rifornimento_service.modifica_rifornimento(
        db,
        veicolo_id,
        rifornimento_id,
        utente.id_utente,
        dati
    )

@router.delete(
    "/{rifornimento_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def elimina_rifornimento(
        veicolo_id: int,
        rifornimento_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user),
):
    rifornimento_service.elimina_rifornimento(
        db,
        veicolo_id,
        rifornimento_id,
        utente.id_utente,
    )