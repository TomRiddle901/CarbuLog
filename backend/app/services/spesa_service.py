from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.spesa import Spesa
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.categoria_spesa import CategoriaSpesa

from app.repositories import spesa_repository

from app.schemas.spesa import SpesaCreate, SpesaUpdate

def verifica_accesso_veicolo(db: Session, veicolo_id: int, utente_id: int) -> Veicolo:
    veicolo = db.scalar(select(Veicolo).where(Veicolo.id_veicolo == veicolo_id))

    if veicolo is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    # Il proprietario ha sempre accesso a proprio veicolo
    if veicolo.proprietario_id == utente_id:
        return veicolo

    # Verifica che l'utente sia un collaboratore attivo
    condivisione = db.scalar(select(Condivisione).where(
        Condivisione.veicolo_id == veicolo_id,
        Condivisione.utente_id == utente_id,
        Condivisione.stato == "ATTIVA",
        Condivisione.ruolo.in_(("COLLABORATORE", "LETTORE"))
    ))

    if condivisione is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    return veicolo

def verifica_categoria(db: Session, categoria_id: int, utente_id: int) -> CategoriaSpesa:
    categoria = db.scalar(select(CategoriaSpesa).where(CategoriaSpesa.id_categoria == categoria_id))

    if categoria is None:
        raise HTTPException(
            status_code=404,
            detail="Categoria non trovata"
        )

    if categoria.utente_id is not None and categoria.utente_id != utente_id:
        raise HTTPException(
            status_code=403,
            detail="Non puoi utilizzare questa categoria"
        )

    return categoria

def get_spese_veicolo(db: Session, veicolo_id: int, utente_id: int) -> list[Spesa]:
    verifica_accesso_veicolo(db, veicolo_id, utente_id)

    return spesa_repository.get_by_veicolo(db, veicolo_id)

def crea_spesa(db: Session, veicolo_id: int, utente_id: int, dati: SpesaCreate) -> Spesa:
    verifica_accesso_veicolo(db, veicolo_id, utente_id)

    verifica_categoria(db, dati.categoria_id, utente_id)

    nuova_spesa = Spesa(
        veicolo_id=veicolo_id,
        utente_id=utente_id,
        categoria_id=dati.categoria_id,
        importo=dati.importo,
        data_spesa=dati.data_spesa,
        descrizione=dati.descrizione
    )

    try:
        spesa_repository.create(db, nuova_spesa)
        db.commit()
        db.refresh(nuova_spesa)
    except Exception:
        db.rollback()
        raise

    return nuova_spesa

def modifica_spesa(db: Session, veicolo_id: int, spesa_id: int, utente_id: int, dati: SpesaUpdate) -> Spesa:
    veicolo = verifica_accesso_veicolo(db, veicolo_id, utente_id)

    spesa = spesa_repository.get_by_id(db, spesa_id)

    if spesa is None or spesa.veicolo_id != veicolo_id:
        raise HTTPException(
            status_code=404,
            detail="Spesa non trovata"
        )

    # Il collaboratore può modificare soltanto le proprie spese
    if veicolo.proprietario_id != utente_id and spesa.utente_id != utente_id:
        raise HTTPException(
            status_code=403,
            detail="Non puoi modificare questa spesa"
        )

    dati_modifica = dati.model_dump(exclude_unset=True)

    # La categoria viene verificata soltanto se è stata modificata
    if "categoria_id" in dati_modifica:
        verifica_categoria(db, dati_modifica["categoria_id"], utente_id)

    try:
        spesa_repository.update(db, spesa, dati_modifica)

        db.commit()
        db.refresh(spesa)

    except Exception:
        db.rollback()
        raise

    return spesa

def elimina_spesa(db: Session, veicolo_id: int, utente_id: int, spesa_id: int) -> None:
    veicolo = verifica_accesso_veicolo(db, veicolo_id, utente_id)

    spesa = spesa_repository.get_by_id(db, spesa_id)

    if spesa is None or spesa.veicolo_id != veicolo_id:
        raise HTTPException(
            status_code=404,
            detail="Spesa non trovata"
        )

    # Il collaboratore può eliminare solo le proprie spese
    if veicolo.proprietario_id != utente_id and spesa.utente_id != utente_id:
        raise HTTPException(
            status_code=403,
            detail="Non puoi eliminare questa spesa"
        )

    try:
        spesa_repository.delete(db, spesa)
        db.commit()

    except Exception:
        db.rollback()
        raise