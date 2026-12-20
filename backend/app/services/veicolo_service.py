from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.condivisione import Condivisione
from app.models.veicolo import Veicolo
from app.repositories import veicolo_repository
from app.schemas.veicolo import VeicoloCreate, VeicoloUpdate

