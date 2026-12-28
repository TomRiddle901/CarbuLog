from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.manutenzione import Manutenzione
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione

from app.repositories import manutenzione_repository
from app.repositories import veicolo_repository

from app.schemas.manutenzione import (
    ManutenzioneCreate,
    ManutenzioneUpdate
)

from app.services.permissions import verifica_permesso_scrittura_veicolo


def verifica_accesso_veicolo(
    db: Session,
    veicolo_id: int,
    utente_id: int
) -> Veicolo:
    veicolo = db.scalar(
        select(Veicolo).where(
            Veicolo.id_veicolo == veicolo_id
        )
    )

    if veicolo is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    # Il proprietario ha sempre accesso al proprio veicolo
    if veicolo.proprietario_id == utente_id:
        return veicolo

    # Collaboratori e lettori attivi possono visualizzare il veicolo
    condivisione = db.scalar(
        select(Condivisione).where(
            Condivisione.veicolo_id == veicolo_id,
            Condivisione.utente_id == utente_id,
            Condivisione.stato == "ATTIVA",
            Condivisione.ruolo.in_(("COLLABORATORE", "LETTORE"))
        )
    )

    if condivisione is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    return veicolo


def normalizza_dati_manutenzione(dati: dict) -> dict:
    campi_testuali = ("tipo", "descrizione")

    for campo in campi_testuali:
        if campo not in dati or dati[campo] is None:
            continue

        valore = dati[campo].strip()

        if not valore:
            raise HTTPException(
                status_code=422,
                detail=f"Il campo {campo} non può essere vuoto"
            )

        dati[campo] = valore

    return dati


def get_manutenzioni_veicolo(
    db: Session,
    veicolo_id: int,
    utente_id: int
) -> list[Manutenzione]:
    verifica_accesso_veicolo(
        db,
        veicolo_id,
        utente_id
    )

    return manutenzione_repository.get_by_veicolo(
        db,
        veicolo_id
    )


def crea_manutenzione(
    db: Session,
    veicolo_id: int,
    utente_id: int,
    dati: ManutenzioneCreate
) -> Manutenzione:
    try:
        # Acquisisce il lock sul veicolo
        veicolo = veicolo_repository.get_by_id_for_update(
            db,
            veicolo_id
        )

        if veicolo is None:
            raise HTTPException(
                status_code=404,
                detail="Veicolo non trovato"
            )

        # Verifica i permessi dopo aver acquisito il lock
        verifica_permesso_scrittura_veicolo(
            db,
            veicolo_id,
            utente_id
        )

        dati_creazione = dati.model_dump()
        normalizza_dati_manutenzione(dati_creazione)

        nuova_manutenzione = Manutenzione(
            veicolo_id=veicolo_id,
            utente_id=utente_id,
            **dati_creazione
        )

        manutenzione_repository.create(
            db,
            nuova_manutenzione
        )

        db.commit()
        db.refresh(nuova_manutenzione)

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise

    return nuova_manutenzione


def modifica_manutenzione(
    db: Session,
    veicolo_id: int,
    manutenzione_id: int,
    utente_id: int,
    dati: ManutenzioneUpdate
) -> Manutenzione:
    try:
        # Acquisisce il lock sul veicolo
        veicolo = veicolo_repository.get_by_id_for_update(
            db,
            veicolo_id
        )

        if veicolo is None:
            raise HTTPException(
                status_code=404,
                detail="Veicolo non trovato"
            )

        # Recupera la manutenzione
        manutenzione = manutenzione_repository.get_by_veicolo_and_id(
            db,
            veicolo_id,
            manutenzione_id
        )

        if manutenzione is None:
            raise HTTPException(
                status_code=404,
                detail="Manutenzione non trovata"
            )

        # Ricarica i dati aggiornati
        db.refresh(manutenzione)

        if manutenzione.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=409,
                detail="La manutenzione è stata modificata da un'altra operazione"
            )

        # Verifica i permessi sulla manutenzione aggiornata
        verifica_permesso_scrittura_veicolo(
            db,
            veicolo_id,
            utente_id,
            manutenzione.utente_id
        )

        dati_modifica = dati.model_dump(exclude_unset=True)

        dati_modifica = normalizza_dati_manutenzione(
            dati_modifica
        )

        manutenzione_repository.update(
            db,
            manutenzione,
            dati_modifica
        )

        db.commit()
        db.refresh(manutenzione)

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise

    return manutenzione


def elimina_manutenzione(
    db: Session,
    veicolo_id: int,
    manutenzione_id: int,
    utente_id: int
) -> None:
    try:
        # Acquisisce il lock sul veicolo
        veicolo = veicolo_repository.get_by_id_for_update(
            db,
            veicolo_id
        )

        if veicolo is None:
            raise HTTPException(
                status_code=404,
                detail="Veicolo non trovato"
            )

        # Recupera la manutenzione
        manutenzione = manutenzione_repository.get_by_veicolo_and_id(
            db,
            veicolo_id,
            manutenzione_id
        )

        if manutenzione is None:
            raise HTTPException(
                status_code=404,
                detail="Manutenzione non trovata"
            )

        # Ricarica i dati aggiornati
        db.refresh(manutenzione)

        if manutenzione.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=409,
                detail="La manutenzione è stata modificata da un'altra operazione"
            )

        # Verifica i permessi sulla manutenzione aggiornata
        verifica_permesso_scrittura_veicolo(
            db,
            veicolo_id,
            utente_id,
            manutenzione.utente_id
        )

        manutenzione_repository.delete(
            db,
            manutenzione
        )

        db.commit()

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise