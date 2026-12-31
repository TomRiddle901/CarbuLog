from sqlalchemy import select, and_, or_
from sqlalchemy.orm import Session

from app.models.rifornimento import Rifornimento


def get_by_id(
    db: Session,
    rifornimento_id: int
) -> Rifornimento | None:
    statement = (
        select(Rifornimento)
        .where(Rifornimento.id_rifornimento == rifornimento_id)
        .execution_options(populate_existing=True)
    )

    return db.scalar(statement)


def get_by_id_for_update(
    db: Session,
    rifornimento_id: int
) -> Rifornimento | None:
    statement = (
        select(Rifornimento)
        .where(Rifornimento.id_rifornimento == rifornimento_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return db.scalar(statement)


def get_by_veicolo(
    db: Session,
    veicolo_id: int
) -> list[Rifornimento]:
    statement = (
        select(Rifornimento)
        .where(Rifornimento.veicolo_id == veicolo_id)
        .order_by(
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
    statement = (
        select(Rifornimento)
        .where(
            Rifornimento.id_rifornimento == rifornimento_id,
            Rifornimento.veicolo_id == veicolo_id
        )
        .execution_options(populate_existing=True)
    )

    return db.scalar(statement)


def create(
    db: Session,
    rifornimento: Rifornimento
) -> Rifornimento:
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


def delete(
    db: Session,
    rifornimento: Rifornimento
) -> None:
    db.delete(rifornimento)
    db.flush()


def get_precedente(
    db: Session,
    veicolo_id: int,
    data_ora,
    rifornimento_id: int,
    escludi_id: int | None = None
) -> Rifornimento | None:
    statement = select(Rifornimento).where(
        Rifornimento.veicolo_id == veicolo_id,
        or_(
            Rifornimento.data_ora < data_ora,
            and_(
                Rifornimento.data_ora == data_ora,
                Rifornimento.id_rifornimento < rifornimento_id
            )
        )
    )

    if escludi_id is not None:
        statement = statement.where(
            Rifornimento.id_rifornimento != escludi_id
        )

    statement = (
        statement
        .order_by(
            Rifornimento.data_ora.desc(),
            Rifornimento.id_rifornimento.desc()
        )
        .limit(1)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return db.scalar(statement)


def get_successivo(
    db: Session,
    veicolo_id: int,
    data_ora,
    rifornimento_id: int,
    escludi_id: int | None = None
) -> Rifornimento | None:
    statement = select(Rifornimento).where(
        Rifornimento.veicolo_id == veicolo_id,
        or_(
            Rifornimento.data_ora > data_ora,
            and_(
                Rifornimento.data_ora == data_ora,
                Rifornimento.id_rifornimento > rifornimento_id
            )
        )
    )

    if escludi_id is not None:
        statement = statement.where(
            Rifornimento.id_rifornimento != escludi_id
        )

    statement = (
        statement
        .order_by(
            Rifornimento.data_ora.asc(),
            Rifornimento.id_rifornimento.asc()
        )
        .limit(1)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return db.scalar(statement)