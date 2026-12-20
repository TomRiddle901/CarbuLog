from sqlalchemy import delete as sql_delete, exists, or_, select
from sqlalchemy.orm import Session

from app.models.alimentazione import Alimentazione
from app.models.condivisione import Condivisione
from app.models.veicolo import Veicolo
from app.models.veicolo_alimentazione import VeicoloAlimentazione

def get_by_id(db: Session, veicolo_id: int) -> Veicolo | None:
    statement = select(Veicolo).where(Veicolo.id_veicolo == veicolo_id)

    return db.scalar(statement)

def get_accessibili(db: Session, utente_id: int) -> list[Veicolo]:
    condivisione_attiva = exists(
        select(Condivisione.id_condivisione).where(
            Condivisione.veicolo_id == Veicolo.id_veicolo,
            Condivisione.utente_id == Veicolo.id_veicolo,
            Condivisione.stato == "ATTIVA",
            Condivisione.ruolo == "COLLABORATORE"
        )
    )

    statement = (
        select(Veicolo).where(
            or_(
                Veicolo.proprietario_id == utente_id,
                condivisione_attiva
            )
        ).order_by(Veicolo.nome_personalizzato)
    )

    return list(db.scalars(statement).all())

def get_alimentazioni_by_veicolo(db: Session, veicolo_id: int) -> list[Alimentazione]:
    statement = (
        select(Alimentazione).join(
            VeicoloAlimentazione,
            VeicoloAlimentazione.alimentazione_id == Alimentazione.id_alimentazione
        ).where(
            VeicoloAlimentazione.veicolo_id == veicolo_id
        ).order_by(Alimentazione.nome)
    )

    return list(db.scalars(statement).all())

def create(db: Session, veicolo: Veicolo) -> Veicolo:
    db.add(veicolo)
    db.flush()
    db.refresh(veicolo)

    return veicolo

def update(db: Session, veicolo: Veicolo, dati: dict) -> Veicolo:
    for campo, valore in dati.items():
        setattr(veicolo, campo, valore)

    db.flush()
    db.refresh(veicolo)
    return veicolo

def set_alimentazione(db: Session, veicolo_id: int, alimentazione_ids: list[int]) -> None:
    statement = sql_delete(VeicoloAlimentazione).where(
        VeicoloAlimentazione.veicolo_id == veicolo_id
    )

    db.execute(statement)

    associazioni = [
        VeicoloAlimentazione(
            alimentazione_id=alimentazione_id,
            veicolo_id=veicolo_id
        )
        for alimentazione_id in alimentazione_ids
    ]

    db.add_all(associazioni)
    db.flush()

def delete(db: Session, veicolo: Veicolo) -> None:
    db.delete(veicolo)
    db.flush()