from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.utente import Utente
from app.schemas.promemoria import PromemoriaUpdate, PromemoriaCreate, PromemoriaResponse
from app.services import promemoria_service

router = APIRouter(
    prefix="/api/veicoli/{veicolo_id}/promemoria",
    tags=["Promemoria"],
)

@router.get(
    "",
    response_model=PromemoriaResponse,
    status_code=status.HTTP_200_OK
)
def elenco_promemoria(
        veicolo_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return promemoria_service.get_promemoria_veicolo(
        db,
        veicolo_id,
        utente.id_utente
    )

@router.post(
    "",
    response_model=PromemoriaResponse,
    status_code=status.HTTP_201_CREATED
)
def crea_nuovo_promemoria(
        veicolo_id: int,
        dati: PromemoriaCreate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return promemoria_service.crea_promemoria(
        db,
        veicolo_id,
        utente.id_utente,
        dati
    )

@router.patch(
    "/{promemoria_id}",
    response_model=PromemoriaResponse,
    status_code=status.HTTP_200_OK
)
def aggiorna_promemoria(
        veicolo_id: int,
        promemoria_id: int,
        dati: PromemoriaUpdate,
        db: Session = Depends(get_db),
        uetente: Utente = Depends(get_current_user)
):
    return promemoria_service.modifica_promemoria(
        db,
        veicolo_id,
        promemoria_id,
        uetente.id_utente,
        dati
    )

@router.delete(
    "/{promemoria_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def elimina_promemoria_endpoint(
        veicolo_id: int,
        promemoria_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    promemoria_service.elimina_promemoria(
        db,
        veicolo_id,
        promemoria_id,
        utente.id_utente
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)