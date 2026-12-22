from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.spesa import Spesa

def get_by_id(db: Session, spesa_id: int) -> Spesa | None:
    statement = select(Spesa).where(
        Spesa.id_spesa == spesa_id
    )

    return db.scalar(statement)

def get_by_veicolo(db: Session, veicolo_id: int) -> list[Spesa]:
    statement = (
        select(Spesa)
        .where(Spesa.veicolo_id == veicolo_id)
        .order_by(Spesa.data_spesa.desc())
    )

    return list(db.scalars(statement).all())

def create(db: Session, spesa: Spesa) -> Spesa:
    db.add(spesa)
    db.flush()
    db.refresh(spesa)

    return spesa

def update(db: Session, spesa: Spesa, dati: dict) -> Spesa:
    for campo, valore in dati.items():
        setattr(spesa, campo, valore)

    db.flush()
    db.refresh(spesa)

    return spesa

def delete(db: Session, spesa: Spesa) -> None:
    db.delete(spesa)
    db.flush()