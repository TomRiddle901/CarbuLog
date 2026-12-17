from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.rifornimento import Rifornimento

def get_by_id(db: Session, rifornimento_id: int) -> Rifornimento | None:
    statement = select(Rifornimento).where(Rifornimento.id_rifornimento == rifornimento_id)

    return db.scalar(statement)

def get_by_veicolo(db: Session, veicolo_id: int) -> list[Rifornimento]:
    statement = (
        select(Rifornimento).where(Rifornimento.veicolo_id == veicolo_id).order_by(
            Rifornimento.data_ora.desc(),
            Rifornimento.id_rifornimento.desc()
        )
    )

    return list(db.scalars(statement).all())

def get_by_veicolo_and_id(
        db: Session,
        veicolo_id: int,
        rifornimento_id: int
) -> Rifornimento | None:
    statement = select(Rifornimento).where(
        Rifornimento.id_rifornimento == rifornimento_id,
        Rifornimento.veicolo_id == veicolo_id
    )
    return db.scalar(statement)

def create(db: Session, rifornimento: Rifornimento) -> Rifornimento:
    db.add(rifornimento)
    db.flush()
    db.refresh(rifornimento)
    return rifornimento

def update(
        db: Session,
        rifornimento: Rifornimento,
        dati: dict
) -> Rifornimento:
    for campo, valore in dati.items():
        setattr(rifornimento, campo, valore)

    db.flush()
    db.refresh(rifornimento)
    return rifornimento

def delete(db: Session, rifornimento: Rifornimento) -> None:
    db.delete(rifornimento)
    db.flush()