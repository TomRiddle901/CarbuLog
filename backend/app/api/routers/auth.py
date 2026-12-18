from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    TokenResponse
)
from app.schemas.utente import UtenteCreate, UtenteResponse
from app.services.auth_service import (
    registra_utente,
    login,
    rinnova_token,
    logout
)
from app.api.dependencies import get_current_user
from app.models.utente import Utente

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

@router.post(
    "/register",
    response_model=UtenteResponse,
    status_code=201
)
def register(dati: UtenteCreate, db: Session = Depends(get_db)):
    return registra_utente(db, dati)

@router.post(
    "/login",
    response_model=TokenResponse
)
def login_endpoint(dati: LoginRequest, db: Session = Depends(get_db)):
    return login(db, str(dati.email), dati.password)

@router.post(
    "/refresh",
    response_model=TokenResponse
)
def refresh_endpoint(dati: RefreshRequest, db: Session = Depends(get_db)):
    return rinnova_token(db, dati.refresh_token)

@router.post(
    "/logout",
    status_code=204
)
def logout_endpoint(dati: RefreshRequest, db: Session = Depends(get_db)):
    logout(db, dati.refresh_token)

@router.get(
    "/me",
    response_model=UtenteResponse
)
def get_me(utente: Utente = Depends(get_current_user)):
    return utente