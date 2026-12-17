from docutils.nodes import date
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.categoria_spesa import CategoriaSpesa
from app.repositories import categoria_spesa_repository
from app.schemas.categoria_spesa import CategoriaSpesaCreate

def get_categorie(
        db: Session,
        utente_id: int
) -> list[CategoriaSpesa]:
    return categoria_spesa_repository.get_by_utente(db, utente_id)

def verifica_categoria_padre(db: Session, categoria_padre_id: int, utente_id: int) -> CategoriaSpesa:
    categoria_padre = categoria_spesa_repository.get_id(db, categoria_padre_id)

    if categoria_padre is None:
        raise HTTPException(
            status_code=404,
            detail="Categoria non trovata"
        )

    if categoria_padre.utente_id is not None and categoria_padre.utente_id != utente_id:
        raise HTTPException(
            status_code=403,
            detail="Non puoi creare sottocategorie con questa categoria"
        )

    if categoria_padre.categoria_padre_id is not None:
        raise HTTPException(
            status_code=400,
            detail="Non puoi creare sottocategorie di altre sottocategorie"
        )

    return categoria_padre

def verifica_unicita(db: Session, nome: str, utente_id: int | None, categoria_padre_id: int | None) -> None:
    categoria_esistente = (
        categoria_spesa_repository.get_by_nome_e_proprietario(db, nome, utente_id, categoria_padre_id)
    )

    if categoria_esistente is not None:
        raise HTTPException(
            status_code=409,
            detail="Esiste già una categoriacon questo nome"
        )

def crea_categoria(db: Session, utente_id: int, dati: CategoriaSpesaCreate) -> CategoriaSpesa:
    categoria_padre_id = dati.categoria_padre_id
    nome = dati.nome.strip()

    if not nome:
        raise HTTPException(
            status_code=422,
            detail="Il nome della categoria non può essere vuoto"
        )

    if categoria_padre_id is not None:
        verifica_categoria_padre(db, categoria_padre_id, utente_id)

    verifica_unicita(db, nome, utente_id, categoria_padre_id)

    nuova_categoria = CategoriaSpesa(
        utente_id=utente_id,
        categoria_padre_id=categoria_padre_id,
        nome=nome,
        descrizione=dati.descrizione
    )

    try:
        categoria_spesa_repository.create(db, nuova_categoria)
        db.commit()
        db.refresh(nuova_categoria)
    except Exception:
        db.rollback()
        raise
    return nuova_categoria