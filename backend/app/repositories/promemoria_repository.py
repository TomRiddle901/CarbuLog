from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.promemoria import Promemoria

def get_by_id(db: Session, promemoria_id: int) -> Promemoria | None:
    return db.get(Promemoria, promemoria_id)

def get_by_veicolo(db: Session, veicolo_id: int) -> list[Promemoria]:
    query = (
        select(Promemoria).where(Promemoria.veicolo_id == veicolo_id).order_by(
            Promemoria.data_scadenza.asc(),
            Promemoria.chilometraggio_scadenza.asc(),
            Promemoria.id_promemoria.asc()
        )
    )

    return list(db.scalars(query).all())

def get_by_veicolo_and_id(
        db: Session,
        veicolo_id: int,
        promemoria_id: int
) -> Promemoria | None:
    query = select(Promemoria).where(
        Promemoria.veicolo_id == veicolo_id,
        Promemoria.id_promemoria == promemoria_id
    )

    return db.scalars(query).first()

def crate(
        db: Session,
        dati: dict
) -> Promemoria:
    promemoria = Promemoria(**dati)

    db.add(promemoria)
    db.commit()
    db.refresh(promemoria)

    return promemoria

def update(
        db: Session,
        promemoria: Promemoria,
        dati: dict
) -> Promemoria:
    for campo, valore in dati.items():
        setattr(promemoria, campo, valore)

    db.flush()
    db.refresh(promemoria)

    return promemoria

def delete(
        db: Session,
        promemoria: Promemoria
) -> None:
    db.delete(promemoria)
    db.flush()