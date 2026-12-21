from http.cookiejar import DefaultCookiePolicy
from sys import prefix

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.utente import Utente
from app.schemas.condivisione import CondivisioneCreate, CondivisioneResponse
from app.services import condivisione_service

router = APIRouter(
    prefix="/api",
    tags=["Condivisioni"]
)

# Condivisioni di un veicolo
@router.get(
    "/veicoli/{veicolo_id}/condivisioni",
    response_model=list[CondivisioneResponse]
)
def elenco_condivisioni_veicolo(
        veicolo_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return condivisione_service.get_condivisioni_ricevute(
        db,
        veicolo_id,
        utente.id_utente
    )

@router.post(
    "/veicoli/{veicolo_id}/condivisioni",
    response_model=CondivisioneResponse,
    status_code=status.HTTP_201_CREATED
)
def invita_utente(
        veicolo_id: int,
        dati: CondivisioneCreate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return condivisione_service.invita_utente(
        db,
        veicolo_id,
        utente.id_utente,
        dati
    )

# Condivisioni ricevute
@router.get(
    "/condivisioni/ricevute",
    response_model=list[CondivisioneResponse]
)
def elenco_condivisioni_ricevute(
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return condivisione_service.get_condivisioni_ricevute(
        db,
        utente.id_utente
    )

# Gestione degli inviti
@router.post(
    "/condivisioni/{condivisione_id}/accetta",
    response_model=CondivisioneResponse
)
def accetta_invito(
        condivisione_id: int,
        db: Session = Depends(get_db),
        utete: Utente = Depends(get_current_user)
):
    return condivisione_service.accetta_invito(
        db,
        condivisione_id,
        utete.id_utente
    )

@router.delete(
    "/condivisioni/{condivisione_id}/invito",
    status_code=status.HTTP_204_NO_CONTENT
)
def annulla_invito(
        condivisione_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    condivisione_service.annulla_invito(
        db,
        condivisione_id,
        utente.id_utente
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)

# Revoca e ripristino
@router.post(
    "/condivisioni/{condivisione_id}/revoca",
    response_model=CondivisioneResponse
)
def revoca_condivisione(
        condivisione_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return condivisione_service.revoca_condivisione(
        db,
        condivisione_id,
        utente.id_utente
    )

@router.post(
    "/condivisioni/{condivisione_id}/ripristina",
    response_model=CondivisioneResponse
)
def ripristina_condivisione(
        condivisione_id: int,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return condivisione_service.ripristina_condivisione(
        db,
        condivisione_id,
        utente.id_utente
    )