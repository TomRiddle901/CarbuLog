from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.condivisione import Condivisione
from app.models.veicolo import Veicolo
from app.repositories import veicolo_repository
from app.schemas.veicolo import VeicoloCreate, VeicoloUpdate, VeicoloResponse
from app.schemas.alimentazione import AlimentazioneResponse

def verifica_accesso_veicolo(db: Session, veicolo_id: int, utente_id: int) -> Veicolo:
    veicolo = veicolo_repository.get_by_id(db, veicolo_id)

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

def verifica_proprietario(veicolo: Veicolo, utente_id: int) -> None:
    if veicolo.proprietario_id != utente_id:
        raise HTTPException(
            status_code=403,
            detail="Solo il proprietario può modificare questo veicolo"
        )

def verifica_alimentazioni(db: Session, alimentazione_ids: list[int]) -> None:
    if len(alimentazione_ids) != len(set(alimentazione_ids)):
        raise HTTPException(
            status_code=422,
            detail="Non puoi specificare la stessa alimentazione più volte"
        )

    alimentazioni = veicolo_repository.get_alimentazioni_by_ids(db, alimentazione_ids)

    if len(alimentazioni) != len(alimentazione_ids):
        raise HTTPException(
            status_code=404,
            detail="Una o più alimentazioni non sono state trovate"
        )

def normalizza_dati_veicolo(dati: dict) -> dict:
    for campo in ("nome_personalizzato", "marca", "modello"):
        if campo in dati:
            valore = dati[campo].strip()

            if not valore:
                raise HTTPException(
                    status_code=422,
                    detail=f"Il campo {campo} non può essere vuoto"
                )
            dati[campo] = valore

    if "targa" in dati and dati["targa"] is not None:
        dati["targa"] = dati["targa"].strip() or None

    return dati

def costruisci_veicolo_response(db: Session, veicolo: Veicolo) -> VeicoloResponse:
    alimentazioni = veicolo_repository.get_alimentazioni_by_veicolo(db, veicolo.id_veicolo)

    return VeicoloResponse(
        id_veicolo=veicolo.id_veicolo,
        nome_personalizzato=veicolo.nome_personalizzato,
        marca=veicolo.marca,
        modello=veicolo.modello,
        targa=veicolo.targa,
        anno=veicolo.anno,
        chilometraggio=veicolo.chilometraggio,
        data_creazione=veicolo.data_creazione,
        alimentazioni=[
            AlimentazioneResponse.model_validate(alimentazione)
            for alimentazione in alimentazioni
        ]
    )

def get_veicoli(db: Session, utente_id: int) -> list[VeicoloResponse]:
    veicoli = veicolo_repository.get_accessibili(db, utente_id)

    return [
        costruisci_veicolo_response(db, veicolo)
        for veicolo in veicoli
    ]

def get_veicolo(db: Session, veicolo_id: int, utente_id: int) -> VeicoloResponse:
    veicolo = verifica_accesso_veicolo(db, veicolo_id, utente_id)

    return costruisci_veicolo_response(db, veicolo)

def crea_veicolo(db: Session, utente_id: int, dati: VeicoloCreate) -> VeicoloResponse:
    dati_creazione = dati.model_dump(exclude={"alimentazioni"})

    alimentazione_ids = dati.alimentazioni

    normalizza_dati_veicolo(dati_creazione)
    verifica_alimentazioni(db, alimentazione_ids)

    nuovo_veicolo = Veicolo(
        proprietario_id=utente_id,
        **dati_creazione
    )

    try:
        veicolo_repository.create(db, nuovo_veicolo)

        veicolo_repository.set_alimentazioni(db, nuovo_veicolo.id_veicolo, alimentazione_ids)

        db.commit()
        db.refresh(nuovo_veicolo)

    except Exception:
        db.rollback()
        raise

    return costruisci_veicolo_response(db, nuovo_veicolo)

def modifica_veicolo(db: Session, veicolo_id: int, utente_id: int, dati: VeicoloUpdate) -> VeicoloResponse:
    veicolo = veicolo_repository.get_by_id_for_update(
        db,
        veicolo_id
    )

    if veicolo is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    verifica_proprietario(veicolo, utente_id)

    verifica_proprietario(veicolo, utente_id)

    dati_modifica = dati.model_dump(exclude_unset=True)

    alimentazione_ids = dati_modifica.pop("alimentazioni", None)

    normalizza_dati_veicolo(dati_modifica)

    if alimentazione_ids is not None:
        verifica_alimentazioni(db, alimentazione_ids)

    try:
        if dati_modifica:
            veicolo_repository.update(db, veicolo, dati_modifica)

        if alimentazione_ids is not None:
            veicolo_repository.set_alimentazioni(db, veicolo_id, alimentazione_ids)

        db.commit()
        db.refresh(veicolo)

    except Exception:
        db.rollback()
        raise

    return costruisci_veicolo_response(db, veicolo)

def elimina_veicolo(db: Session, veicolo_id: int, utente_id: int) -> None:
    veicolo = veicolo_repository.get_by_id_for_update(
        db,
        veicolo_id
    )

    if veicolo is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    verifica_proprietario(veicolo, utente_id)

    verifica_proprietario(veicolo, utente_id)

    try:
        veicolo_repository.delete(db, veicolo)

        db.commit()

    except Exception:
        db.rollback()
        raise