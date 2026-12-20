from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.utente import Utente
from app.schemas.veicolo import VeicoloResponse, VeicoloUpdate, VeicoloCreate
from app.services import veicolo_service

router = APIRouter(
    prefix="/api/veicoli/",
    tags=["Veicoli"]
)

@router.get(
    "",
    response_model=list[VeicoloResponse]
)
def elenco_veicoli(
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return veicolo_service.get_veicoli(db, utente.id_utente)

@router.get(
    "/{veicolo_id}",
    response_model=VeicoloResponse
)
def dettaglio_veicolo(
        veicolo_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return veicolo_service.get_veicolo(db, veicolo_id, utente.id_utente)

@router.post(
    "",
    response_model=VeicoloResponse,
    status_code=status.HTTP_201_CREATED
)
def crea_veicolo(
        dati: VeicoloCreate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return veicolo_service.crea_veicolo(db, utente.id_utente, dati)

@router.patch(
    "/{veicolo_id}",
    response_model=VeicoloResponse
)
def modifica_veicolo(
        veicolo_id: int,
        dati: VeicoloUpdate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return veicolo_service.modifica_veicolo(db, veicolo_id, utente.id_utente, dati)

@router.delete(
    "/{veicolo_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def elimina_veicolo(
        veicolo_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    veicolo_service.elimina_veicolo(db, veicolo_id, utente.id_utente)
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)