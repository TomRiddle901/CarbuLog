from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.spesa import Spesa

def get_by_id(db: Session, spesa_id: int) -> Spesa | None:
    statement = select(Spesa).where(Spesa.id_spesa == spesa_id)

    return db.scalar(statement)