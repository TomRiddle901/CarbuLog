from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.manutenzione import Manutenzione

def get_by_id(
        db: Session,
        manutenzione_id: int
) -> Manutenzione | None:
    statement = select(Manutenzione).where(
        Manutenzione.id_manutenzione == manutenzione_id
    )

    return db.scalar(statement)

def get_by_veicolo(
        db: Session,
        veicolo_id: int
) -> list[Manutenzione]:
    statement = (
        select(Manutenzione).where(
            Manutenzione.veicolo_id == veicolo_id
        ).order_by(
            Manutenzione.data_intervento.desc(),
            Manutenzione.id_manutenzione.desc()
        )
    )

    return list(db.scalars(statement).all())

def get_by_veicolo_and_id(
        db: Session,
        veicolo_id: int,
        manutenzione_id: int
) -> Manutenzione | None:
    statement = select(Manutenzione).where(
        Manutenzione.id_manutenzione == manutenzione_id,
        Manutenzione.veicolo_id == veicolo_id
    )

    return db.scalar(statement)

def create(
    db: Session,
    manutenzione: Manutenzione,
) -> Manutenzione:
    db.add(manutenzione)
    db.flush()
    db.refresh(manutenzione)

    return manutenzione

def update(
        db: Session,
        manutenzione: Manutenzione,
        dati: dict
) -> Manutenzione:
    for campo, valore in dati.items():
        setattr(manutenzione, campo, valore)

    db.flush()
    db.refresh(manutenzione)

    return manutenzione

def delete(
        db: Session,
        manutenzione: Manutenzione
) -> None:
    db.delete(manutenzione)
    db.flush()