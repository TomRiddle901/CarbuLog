from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import verify_access_token
from app.database.session import get_db
from app.models.utente import Utente


bearer_scheme = HTTPBearer(
    auto_error=False
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
) -> Utente:
    """Restituisce l'utente autenticato tramite access token JWT."""

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenziali di autenticazione non valide",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise unauthorized

    payload = verify_access_token(credentials.credentials)

    if payload is None:
        raise unauthorized

    try:
        user_id = int(payload["sub"])

    except (ValueError, TypeError, KeyError):
        raise unauthorized

    if user_id <= 0:
        raise unauthorized

    utente = db.scalar(
        select(Utente).where(Utente.id_utente == user_id)
    )

    if utente is None:
        raise unauthorized

    return utente