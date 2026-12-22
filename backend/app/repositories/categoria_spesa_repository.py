from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.categoria_spesa import CategoriaSpesa

def get_id(db: Session, categoria_id: int) -> CategoriaSpesa | None:
    statement = select(CategoriaSpesa).where(CategoriaSpesa.id_categoria == categoria_id)
    return db.scalar(statement)

def get_by_utente(db: Session, utente_id: int) -> list[CategoriaSpesa]:
    statement = (select(CategoriaSpesa).where(
        (CategoriaSpesa.utente_id.is_(None)) | (CategoriaSpesa.utente_id == utente_id)
    ).order_by(CategoriaSpesa.categoria_padre_id, CategoriaSpesa.nome))

    return list(db.scalars(statement).all())

def get_by_nome_e_proprietario(db: Session,
                               nome: str,
                               utente_id: int | None,
                               categoria_padre_id: int | None) -> CategoriaSpesa | None:
    statement = select(CategoriaSpesa).where(
        CategoriaSpesa.nome == nome,
        CategoriaSpesa.utente_id == utente_id,
        CategoriaSpesa.categoria_padre_id == categoria_padre_id
    )

    categorie = db.scalars(statement).all()
    nome_normalizzato = nome.strip().casefold()
    return next(
        (
            categoria
            for categoria in categorie
            if categoria.nome.strip().casefold() == nome_normalizzato
        ),
        None
    )

def create(db: Session, categoria: CategoriaSpesa) -> CategoriaSpesa:
    db.add(categoria)
    db.flush()
    db.refresh(categoria)
    return categoria