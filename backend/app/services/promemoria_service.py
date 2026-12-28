from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.promemoria import Promemoria
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione

from app.repositories import promemoria_repository
from app.repositories import veicolo_repository

from app.schemas.promemoria import (
    PromemoriaCreate,
    PromemoriaUpdate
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

    if veicolo.proprietario_id == utente_id:
        return veicolo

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


def normalizza_dati_promemoria(dati: dict) -> dict:
    if "titolo" in dati and dati["titolo"] is not None:
        titolo = dati["titolo"].strip()

        if not titolo:
            raise HTTPException(
                status_code=422,
                detail="Il titolo non può essere vuoto"
            )

        dati["titolo"] = titolo

    if "descrizione" in dati and dati["descrizione"] is not None:
        descrizione = dati["descrizione"].strip()

        dati["descrizione"] = descrizione if descrizione else None

    return dati


def verifica_scadenze(
    data_scadenza,
    chilometraggio_scadenza
) -> None:
    if data_scadenza is None and chilometraggio_scadenza is None:
        raise HTTPException(
            status_code=422,
            detail="Deve essere specificata almeno una scadenza"
        )


def get_promemoria_veicolo(
    db: Session,
    veicolo_id: int,
    utente_id: int
) -> list[Promemoria]:
    verifica_accesso_veicolo(
        db,
        veicolo_id,
        utente_id
    )

    return promemoria_repository.get_by_veicolo(
        db,
        veicolo_id
    )


def crea_promemoria(
    db: Session,
    veicolo_id: int,
    utente_id: int,
    dati: PromemoriaCreate
) -> Promemoria:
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
        dati_creazione = normalizza_dati_promemoria(dati_creazione)

        verifica_scadenze(
            dati_creazione["data_scadenza"],
            dati_creazione["chilometraggio_scadenza"]
        )

        dati_creazione["veicolo_id"] = veicolo_id
        dati_creazione["utente_id"] = utente_id

        nuovo_promemoria = promemoria_repository.create(
            db,
            dati_creazione
        )

        db.commit()
        db.refresh(nuovo_promemoria)

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise

    return nuovo_promemoria


def modifica_promemoria(
    db: Session,
    veicolo_id: int,
    promemoria_id: int,
    utente_id: int,
    dati: PromemoriaUpdate
) -> Promemoria:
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

        promemoria = promemoria_repository.get_by_veicolo_and_id(
            db,
            veicolo_id,
            promemoria_id
        )

        if promemoria is None:
            raise HTTPException(
                status_code=404,
                detail="Promemoria non trovato"
            )

        # Ricarica i dati aggiornati dal database
        db.refresh(promemoria)

        # Verifica nuovamente l'appartenenza al veicolo
        if promemoria.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=404,
                detail="Promemoria non trovato"
            )

        # Verifica i permessi usando l'autore aggiornato
        verifica_permesso_scrittura_veicolo(
            db,
            veicolo_id,
            utente_id,
            promemoria.utente_id
        )

        dati_modifica = dati.model_dump(exclude_unset=True)
        dati_modifica = normalizza_dati_promemoria(dati_modifica)

        data_scadenza = dati_modifica.get(
            "data_scadenza",
            promemoria.data_scadenza
        )

        chilometraggio_scadenza = dati_modifica.get(
            "chilometraggio_scadenza",
            promemoria.chilometraggio_scadenza
        )

        verifica_scadenze(
            data_scadenza,
            chilometraggio_scadenza
        )

        promemoria_repository.update(
            db,
            promemoria,
            dati_modifica
        )

        db.commit()
        db.refresh(promemoria)

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise

    return promemoria


def elimina_promemoria(
    db: Session,
    veicolo_id: int,
    promemoria_id: int,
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

        promemoria = promemoria_repository.get_by_veicolo_and_id(
            db,
            veicolo_id,
            promemoria_id
        )

        if promemoria is None:
            raise HTTPException(
                status_code=404,
                detail="Promemoria non trovato"
            )

        # Ricarica i dati aggiornati dal database
        db.refresh(promemoria)

        if promemoria.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=404,
                detail="Promemoria non trovato"
            )

        # Il proprietario può eliminare qualsiasi promemoria.
        # Il collaboratore soltanto quelli creati da lui.
        verifica_permesso_scrittura_veicolo(
            db,
            veicolo_id,
            utente_id,
            promemoria.utente_id
        )

        promemoria_repository.delete(
            db,
            promemoria
        )

        db.commit()

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise