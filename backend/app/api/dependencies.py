from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import verify_access_token
from app.database.session import get_db
from app.models.utente import Utente
from app.models.condivisione import Condivisione
from app.models.veicolo import Veicolo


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


def get_veicolo_accessibile(
    veicolo_id: int,
    utente: Utente = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Veicolo:
    """
    Restituisce un veicolo se l'utente è proprietario
    oppure collaboratore o lettore con condivisione attiva.
    """

    veicolo = db.scalar(
        select(Veicolo).where(
            Veicolo.id_veicolo == veicolo_id
        )
    )

    if veicolo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Veicolo non trovato"
        )

    # Il proprietario ha sempre accesso al proprio veicolo
    if veicolo.proprietario_id == utente.id_utente:
        return veicolo

    # Collaboratori e lettori attivi possono accedere al veicolo
    condivisione = db.scalar(
        select(Condivisione).where(
            Condivisione.veicolo_id == veicolo_id,
            Condivisione.utente_id == utente.id_utente,
            Condivisione.stato == "ATTIVA",
            Condivisione.ruolo.in_(("COLLABORATORE", "LETTORE"))
        )
    )

    if condivisione is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Non hai i permessi per accedere a questo veicolo"
        )

    return veicolo