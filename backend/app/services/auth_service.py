from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    hash_refresh_token
)

from app.models.utente import Utente
from app.models.sessione import Sessione
from app.schemas.utente import UtenteCreate

def _utc_now() -> datetime:
    """Restituisce l'ora UTC senza timezone per MariaDB."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _crea_token_response(utente_id: int, refresh_token: str) -> dict:
    """Prepara la risposta contenente access e refresh token."""
    return {
        "access_token": create_access_token(utente_id),
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


def registra_utente(db: Session, dati: UtenteCreate) -> Utente:
    """Registra un nuovo utente."""

    nuovo_utente = Utente(
        nome=dati.nome,
        email=str(dati.email),
        password_hash=hash_password(dati.password)
    )

    try:
        db.add(nuovo_utente)
        db.commit()
        db.refresh(nuovo_utente)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email già registrata"
        )

    except Exception:
        db.rollback()
        raise

    return nuovo_utente


def login(db: Session, email: str, password: str) -> dict:
    """Verifica le credenziali e crea una nuova sessione."""

    utente = db.scalar(
        select(Utente).where(Utente.email == email)
    )

    if utente is None or not verify_password(
        password, utente.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Email o password non valide"
        )

    refresh_token = create_refresh_token()
    now = _utc_now()

    nuova_sessione = Sessione(
        utente_id=utente.id_utente,
        refresh_token_hash=hash_refresh_token(refresh_token),
        data_scadenza=now + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
    )

    try:
        db.add(nuova_sessione)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return _crea_token_response(
        utente.id_utente,
        refresh_token
    )


def rinnova_token(db: Session, refresh_token: str) -> dict:
    """Verifica e ruota un refresh token."""

    token_hash = hash_refresh_token(refresh_token)

    sessione = db.scalar(
        select(Sessione)
        .where(Sessione.refresh_token_hash == token_hash)
        .with_for_update()
    )

    now = _utc_now()

    if (
        sessione is None
        or sessione.data_revoca is not None
        or sessione.data_scadenza <= now
    ):
        raise HTTPException(
            status_code=401,
            detail="Refresh token non valido o scaduto"
        )

    nuovo_refresh_token = create_refresh_token()

    try:
        sessione.refresh_token_hash = hash_refresh_token(
            nuovo_refresh_token
        )
        sessione.ultimo_utilizzo = now
        sessione.data_scadenza = now + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )

        utente_id = sessione.utente_id

        db.commit()

    except Exception:
        db.rollback()
        raise

    return _crea_token_response(
        utente_id,
        nuovo_refresh_token
    )


def logout(db: Session, refresh_token: str) -> None:
    """Revoca la sessione associata al refresh token."""

    token_hash = hash_refresh_token(refresh_token)

    sessione = db.scalar(
        select(Sessione)
        .where(Sessione.refresh_token_hash == token_hash)
        .with_for_update()
    )

    if sessione is None or sessione.data_revoca is not None:
        return

    try:
        sessione.data_revoca = _utc_now()
        db.commit()

    except Exception:
        db.rollback()
        raise