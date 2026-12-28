from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.repositories import condivisione_repository


def verifica_permesso_scrittura_veicolo(
        db: Session,
        veicolo_id: int,
        utente_id: int,
        record_autore_id: int | None = None
) -> Veicolo:
    """
    Verifica i permessi di scrittura su un veicolo.

    Proprietario:
        Può creare, modificare ed eliminare qualsiasi record.

    Collaboratore:
        Può creare record e modificare/eliminare soltanto i propri.

    Lettore:
        Può soltanto visualizzare.
    """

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

    # Il proprietario può eseguire qualsiasi operazione
    if veicolo.proprietario_id == utente_id:
        return veicolo

    # Lettura corrente con FOR UPDATE:
    # impedisce di utilizzare una condivisione modificata
    # da un'altra transazione senza averne verificato
    # lo stato aggiornato.
    condivisione = (
        condivisione_repository.get_by_utente_veicolo_for_update(
            db,
            utente_id,
            veicolo_id
        )
    )

    if (
        condivisione is None
        or condivisione.stato != "ATTIVA"
    ):
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    # Il lettore non può effettuare operazioni di scrittura
    if condivisione.ruolo != "COLLABORATORE":
        raise HTTPException(
            status_code=403,
            detail="Non hai i permessi per modificare questo veicolo"
        )

    # Il collaboratore può intervenire soltanto sui propri record
    if (
        record_autore_id is not None
        and record_autore_id != utente_id
    ):
        raise HTTPException(
            status_code=403,
            detail="Non puoi modificare questo record"
        )

    return veicolo