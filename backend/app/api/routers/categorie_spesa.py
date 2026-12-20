from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.utente import Utente
from app.schemas.categoria_spesa import (
    CategoriaSpesaCreate,
    CategoriaSpesaResponse
)
from app.services import categoria_spesa_service

router = APIRouter(
    prefix="/api/categoria-spesa",
    tags=["Categorie di spesa"]
)

@router.get(
    "",
    response_model=list[CategoriaSpesaResponse]
)
def get_categoria_spesa(
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return categoria_spesa_service.get_categorie(db, utente.id_utente)

@router.post(
    "",
    response_model=CategoriaSpesaResponse,
    status_code=status.HTTP_201_CREATED
)
def crea_categoria(
        dati: CategoriaSpesaCreate,
        db: Session = Depends(get_db),
        utente: Utente = Depends(get_current_user)
):
    return categoria_spesa_service.crea_categoria(db, utente.id_utente, dati,)

