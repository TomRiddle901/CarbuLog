from sqlalchemy import exists, or_, select
from sqlalchemy import delete as sql_delete
from sqlalchemy.orm import Session

from app.models.alimentazione import Alimentazione
from app.models.condivisione import Condivisione
from app.models.veicolo import Veicolo
from app.models.veicolo_alimentazione import VeicoloAlimentazione

def get_by_id(db: Session, veicolo_id: int) -> Veicolo | None:
    statement = select(Veicolo).where(
        Veicolo.id_veicolo == veicolo_id
    )

    return db.scalar(statement)

def get_by_id_for_update(db: Session, veicolo_id: int) -> Veicolo | None:
    statement = (
        select(Veicolo)
        .where(Veicolo.id_veicolo == veicolo_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return db.scalar(statement)

def get_accessibili(db: Session, utente_id: int) -> list[Veicolo]:
    condivisione_attiva = exists(
        select(Condivisione.id_condivisione).where(
            Condivisione.veicolo_id == Veicolo.id_veicolo,
            Condivisione.utente_id == utente_id,
            Condivisione.stato == "ATTIVA",
            Condivisione.ruolo.in_(("COLLABORATORE", "LETTORE"))
        )
    )

    statement = (
        select(Veicolo)
        .where(
            or_(
                Veicolo.proprietario_id == utente_id,
                condivisione_attiva
            )
        )
        .order_by(Veicolo.nome_personalizzato)
    )

    return list(db.scalars(statement).all())


def get_alimentazioni_by_ids(
    db: Session,
    alimentazione_ids: list[int]
) -> list[Alimentazione]:
    statement = (
        select(Alimentazione)
        .where(Alimentazione.id_alimentazione.in_(alimentazione_ids))
        .order_by(Alimentazione.nome)
    )

    return list(db.scalars(statement).all())


def get_alimentazioni_by_veicolo(
    db: Session,
    veicolo_id: int
) -> list[Alimentazione]:
    statement = (
        select(Alimentazione)
        .join(
            VeicoloAlimentazione,
            VeicoloAlimentazione.alimentazione_id
            == Alimentazione.id_alimentazione
        )
        .where(VeicoloAlimentazione.veicolo_id == veicolo_id)
        .order_by(Alimentazione.nome)
    )

    return list(db.scalars(statement).all())


def create(db: Session, veicolo: Veicolo) -> Veicolo:
    db.add(veicolo)
    db.flush()
    db.refresh(veicolo)

    return veicolo


def update(
    db: Session,
    veicolo: Veicolo,
    dati: dict
) -> Veicolo:
    for campo, valore in dati.items():
        setattr(veicolo, campo, valore)

    db.flush()
    db.refresh(veicolo)

    return veicolo


def set_alimentazioni(
    db: Session,
    veicolo_id: int,
    alimentazione_ids: list[int]
) -> None:
    statement = sql_delete(VeicoloAlimentazione).where(
        VeicoloAlimentazione.veicolo_id == veicolo_id
    )

    db.execute(statement)

    associazioni = [
        VeicoloAlimentazione(
            veicolo_id=veicolo_id,
            alimentazione_id=alimentazione_id
        )
        for alimentazione_id in alimentazione_ids
    ]

    db.add_all(associazioni)
    db.flush()

def delete(db: Session, veicolo: Veicolo) -> None:
    db.delete(veicolo)
    db.flush()