from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.utente import Utente
from app.schemas.manutenzione import ManutenzioneUpdate, ManutenzioneCreate, ManutenzioneResponse
from app.services.manutenzione_service import (
    get_manutenzioni_veicolo,
    crea_manutenzione,
    modifica_manutenzione,
    elimina_manutenzione
)

router = APIRouter(
    prefix="/api/veicoli/{veicolo_id}/manutenzioni",
    tags=["Manutenzioni"]
)

@router.get(
    "",
    response_model=list[ManutenzioneResponse],
    status_code=status.HTTP_200_OK
)
def elenco_manutenzioni(
        veicolo_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return get_manutenzioni_veicolo(db, veicolo_id, utente.id_utente)

@router.post(
    "",
    response_model=ManutenzioneResponse,
    status_code=status.HTTP_201_CREATED,
)
def crea_nuova_manutenzione(
    veicolo_id: int,
    dati: ManutenzioneCreate,
    db: Session = Depends(get_db),
    utente: Utente = Depends(get_current_user),
):
    return crea_manutenzione(
        db,
        veicolo_id,
        utente.id_utente,
        dati,
    )

@router.patch(
    "/{manutenzione_id}",
    response_model=ManutenzioneResponse,
    status_code=status.HTTP_200_OK
)
def aggiorna_manutenzione(
        manutenzione_id: int,
        veicolo_id: int,
        dati: ManutenzioneUpdate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return modifica_manutenzione(db, veicolo_id, manutenzione_id, utente.id_utente, dati)

@router.delete(
    "/{manutenzione_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def elimina_manutenzione_endpoint(
    manutenzione_id: knt,
    veicolo_id: int,
    db: Session = Depends(get_db),
    utente: Utente = Depends(get_current_user)
):
    elimina_manutenzione(db, veicolo_id, manutenzione_id, utente.id_utente)

    return Response(status_code=status.HTTP_204_NO_CONTENT)