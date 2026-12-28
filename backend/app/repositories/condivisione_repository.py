from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.condivisione import Condivisione
from app.models.utente import Utente

def get_by_id(db: Session, condivisione_id: int) -> Condivisione | None:
    return db.scalar(
        select(Condivisione).where(Condivisione.id_condivisione == condivisione_id)
    )

def get_by_id_for_update(
        db: Session,
        condivisione_id: int
) -> Condivisione | None:
    return db.scalar(
        select(Condivisione)
        .where(Condivisione.id_condivisione == condivisione_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

def get_by_utente_veicolo(db: Session, utente_id: int, veicolo_id: int) -> Condivisione | None:
    return db.scalar(
        select(Condivisione).where(
            Condivisione.utente_id == utente_id,
            Condivisione.veicolo_id == veicolo_id
        )
    )

def get_by_utente_veicolo_for_update(
        db: Session,
        utente_id: int,
        veicolo_id: int
) -> Condivisione | None:
    return db.scalar(
        select(Condivisione)
        .where(
            Condivisione.utente_id == utente_id,
            Condivisione.veicolo_id == veicolo_id
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

def get_by_veicolo(db: Session, veicolo_id: int) -> list[Condivisione]:
    return list(
        db.scalars(
            select(Condivisione).where(
                Condivisione.veicolo_id == veicolo_id
            ).order_by(
                Condivisione.data_inizio.desc()
            )
        ).all()
    )

def get_by_utente(db: Session, utente_id: int) -> list[Condivisione]:
    return list(
        db.scalars(
            select(Condivisione).where(
                Condivisione.utente_id == utente_id
            ).order_by(
                Condivisione.data_invito.desc()
            )
        ).all()
    )

def get_utente_by_email(db: Session, email: str) -> Utente | None:
    return db.scalar(
        select(Utente).where(
            Utente.email == email
        )
    )

def create(db: Session, condivisione: Condivisione) -> Condivisione:
    db.add(condivisione)
    db.flush()
    db.refresh(condivisione)

    return condivisione

def update(db: Session, condivisione: Condivisione, dati: dict) -> Condivisione:
    for campo, valore in dati.items():
        setattr(condivisione, campo, valore)

    db.flush()
    db.refresh(condivisione)

    return condivisione

def delete(db: Session, condivisione: Condivisione) -> None:
    db.delete(condivisione)
    db.flush()