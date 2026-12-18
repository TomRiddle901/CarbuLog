import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from pwdlib import PasswordHash

from app.core.config import settings

ALGORITHM = "HS256"

password_hash = PasswordHash.recommended()

def hash_password(password: str) -> str:
    """Calcola l'hash Argon2 di una password"""
    return password_hash.hash(password)

def verify_password(password: str, hashed_password: str) -> bool:
    """Verifica una password rispetto a un suo hash"""
    return password_hash.verify(password, hashed_password)

def create_access_token(user_id: int) -> str:
    """Genera un JWT di accesso con durata configurata"""
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "type": "access"
    }

    return jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)

def verify_access_token(token: str) -> dict | None:
    """Verifica firma, scadenza e tipologia della JWT"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])

        if payload.get("type") != "access":
            return None

        if not payload.get("sub"):
            return None

        return  payload

    except JWTError:
        return None

def create_refresh_token() -> str:
    """Genera un refresh token opaco e casuale"""
    return secrets.token_urlsafe(64)

def hash_refresh_token(token: str) -> str:
    """Calcola l'hash SHA-256 del refresh token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()