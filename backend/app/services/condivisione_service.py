from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.condivisione import Condivisione
from app.models.veicolo import Veicolo
from app.repositories import condivisione_repository
from app.repositories import veicolo_repository
from app.schemas.condivisione import CondivisioneCreate

GIORNI_SCADENZA_INVITO = 30
GIORNI_RIPRISTINO = 30

def _utc_now() -> datetime:
    """Restituisce la data e l'ora in UTC senza timezone"""
    return datetime.now(timezone.utc).replace(tzinfo=None)

def _verifica_proprietario(
        db: Session,
        veicolo_id: int,
        utente_id: int
) -> Veicolo:
    """Recupera il veicolo e verifica che appartenga all'utente"""
    veicolo = db.get(Veicolo, veicolo_id)

    if veicolo is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    if veicolo.proprietario_id != utente_id:
        raise HTTPException(
            status_code=403,
            detail="Solo il proprietario può gestire le condivisioni"
        )

    return veicolo

def _e_scaduta(
        condivisione: Condivisione,
        adesso: datetime
) -> bool:
    """Verifica se una condivisione ha superato il periodo previsto"""

    if condivisione.stato == "IN_ATTESA":
        return (
            adesso >= condivisione.data_invito
            + timedelta(days=GIORNI_SCADENZA_INVITO)
        )

    if condivisione.stato == "REVOCATA":
        return (
            condivisione.data_fine is not None
            and adesso > condivisione.data_fine
            + timedelta(days=GIORNI_RIPRISTINO)
        )

    return False

def _elimina_se_scaduta(
        db: Session,
        condivisione: Condivisione,
        adesso: datetime
) -> bool:
    """Elimina una condivisione se ha superato il periodo previsto"""

    if condivisione.stato == "IN_ATTESA":
        scaduta = (
            adesso >= condivisione.data_invito
            + timedelta(days=GIORNI_SCADENZA_INVITO)
        )

    elif condivisione.stato == "REVOCATA":
        scaduta = (
            condivisione.data_fine is not None and adesso > condivisione.data_fine
            + timedelta(days=GIORNI_RIPRISTINO)
        )
    else:
        scaduta = False

    if scaduta:
        condivisione_repository.delete(db, condivisione)
        return True

    return False

def _pulisci_scadenze(
        db: Session,
        condivisioni: list[Condivisione],
        adesso: datetime
) -> list[Condivisione]:
    """Rimuove le condivisioni scadute e restituisce quelle valide"""

    valide = []
    eliminate = False

    for condivisione in condivisioni:
        if _elimina_se_scaduta(db, condivisione, adesso):
            eliminate = True
        else:
            valide.append(condivisione)

    if eliminate:
        db.commit()

    return valide

def get_condivisioni_veicolo(
        db: Session,
        veicolo_id: int,
        utente_id: int
) -> list[Condivisione]:
    """Restituisce le condivisioni di un veicolo al suo proprietario"""
    _verifica_proprietario(db, veicolo_id, utente_id)

    condivisioni = condivisione_repository.get_by_veicolo(db, veicolo_id)

    return _pulisci_scadenze(db, condivisioni, _utc_now())

def get_condivisioni_ricevute(
        db: Session,
        utente_id: int
) -> list[Condivisione]:
    """Restituisce le condivisioni ricevute da un utente"""
    condivisioni = condivisione_repository.get_by_utente(db, utente_id)

    return _pulisci_scadenze(db, condivisioni, _utc_now())

def invita_utente(
        db: Session,
        veicolo_id: int,
        utente_id: int,
        dati: CondivisioneCreate
) -> Condivisione:
    """Invia un invito a un utente per condividere un veicolo"""

    try:
        # 1. Acquisisce il lock del veicolo
        veicolo = veicolo_repository.get_by_id_for_update(
            db,
            veicolo_id
        )

        if veicolo is None:
            raise HTTPException(
                status_code=404,
                detail="Veicolo non trovato"
            )

        # 2. Verifica la proprietà
        if veicolo.proprietario_id != utente_id:
            raise HTTPException(
                status_code=403,
                detail="Solo il proprietario può gestire le condivisioni"
            )

        # 3. Recupera il destinatario
        email = str(dati.email).strip().lower()

        destinatario = condivisione_repository.get_utente_by_email(
            db,
            email
        )

        if destinatario is None:
            raise HTTPException(
                status_code=404,
                detail="Utente destinatario non trovato"
            )

        if destinatario.id_utente == utente_id:
            raise HTTPException(
                status_code=422,
                detail="Non puoi condividere un veicolo con te stesso"
            )

        adesso = _utc_now()

        # 4. Controlla se esiste già una condivisione
        esistente = condivisione_repository.get_by_utente_veicolo_for_update(
            db,
            destinatario.id_utente,
            veicolo_id
        )

        if esistente is not None:
            if _elimina_se_scaduta(db, esistente, adesso):
                pass
            elif esistente.stato == "IN_ATTESA":
                raise HTTPException(
                    status_code=409,
                    detail="Esiste già un invito in attesa per questo utente"
                )
            elif esistente.stato == "ATTIVA":
                raise HTTPException(
                    status_code=409,
                    detail="Il veicolo è già condiviso con questo utente"
                )
            elif esistente.stato == "REVOCATA":
                raise HTTPException(
                    status_code=409,
                    detail="La condivisione è revocata: utilizza il ripristino"
                )

        # 5. Crea il nuovo invito
        nuova_condivisione = Condivisione(
            utente_id=destinatario.id_utente,
            veicolo_id=veicolo_id,
            ruolo=dati.ruolo,
            stato="IN_ATTESA",
            data_invito=adesso,
            data_inizio=None,
            data_fine=None
        )

        condivisione_repository.create(db, nuova_condivisione)

        db.commit()
        db.refresh(nuova_condivisione)

        return nuova_condivisione

    except Exception:
        if db.in_transaction():
            db.rollback()
        raise

def accetta_invito(
        db: Session,
        condivisione_id: int,
        utente_id: int
) -> Condivisione:
    """Permette al destinatario di accettare un invito"""

    condivisione = condivisione_repository.get_by_id(
        db,
        condivisione_id
    )

    if condivisione is None or condivisione.utente_id != utente_id:
        db.rollback()
        raise HTTPException(
            status_code=404,
            detail="Invito non trovato"
        )

    veicolo_id = condivisione.veicolo_id

    try:
        veicolo = veicolo_repository.get_by_id_for_update(
            db,
            veicolo_id
        )

        if veicolo is None:
            raise HTTPException(
                status_code=404,
                detail="Veicolo non trovato"
            )

        condivisione = condivisione_repository.get_by_id_for_update(
            db,
            condivisione_id
        )

        if condivisione is None or condivisione.utente_id != utente_id:
            raise HTTPException(
                status_code=404,
                detail="Invito non trovato"
            )

        if condivisione.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=409,
                detail="La condivisione è stata modificata"
            )

        adesso = _utc_now()

        if _elimina_se_scaduta(db, condivisione, adesso):
            db.commit()
            raise HTTPException(
                status_code=404,
                detail="L'invito è scaduto"
            )

        if condivisione.stato != "IN_ATTESA":
            raise HTTPException(
                status_code=409,
                detail="L'invito non è più in attesa"
            )

        condivisione_repository.update(
            db,
            condivisione,
            {
                "stato": "ATTIVA",
                "data_inizio": adesso,
                "data_fine": None
            }
        )

        db.commit()
        db.refresh(condivisione)

        return condivisione

    except Exception:
        if db.in_transaction():
            db.rollback()
        raise

def annulla_invito(
        db: Session,
        condivisione_id: int,
        utente_id: int
) -> None:
    """Permette al proprietario di annullare un invito in attesa"""

    # 1. Recupera la condivisione per conoscere il veicolo
    condivisione = condivisione_repository.get_by_id(
        db,
        condivisione_id
    )

    if condivisione is None:
        raise HTTPException(
            status_code=404,
            detail="Condivisione non trovata"
        )

    veicolo_id = condivisione.veicolo_id

    try:
        # 2. Acquisisce il lock del veicolo
        veicolo = veicolo_repository.get_by_id_for_update(
            db,
            veicolo_id
        )

        if veicolo is None:
            raise HTTPException(
                status_code=404,
                detail="Veicolo non trovato"
            )

        # 3. Verifica il proprietario
        if veicolo.proprietario_id != utente_id:
            raise HTTPException(
                status_code=403,
                detail="Solo il proprietario può gestire le condivisioni"
            )

        # 4. Recupera nuovamente la condivisione con lock
        condivisione = condivisione_repository.get_by_id_for_update(
            db,
            condivisione_id
        )

        if condivisione is None:
            raise HTTPException(
                status_code=404,
                detail="Condivisione non trovata"
            )

        # 5. Verifica che appartenga ancora allo stesso veicolo
        if condivisione.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=409,
                detail="La condivisione è stata modificata"
            )

        # 6. Verifica lo stato
        if condivisione.stato != "IN_ATTESA":
            raise HTTPException(
                status_code=409,
                detail="È possibile annullare solamente un invito in attesa"
            )

        # 7. Elimina l'invito
        condivisione_repository.delete(db, condivisione)

        db.commit()

    except Exception:
        if db.in_transaction():
            db.rollback()
        raise

def revoca_condivisione(
        db: Session,
        condivisione_id: int,
        utente_id: int
) -> Condivisione:
    """Permette al proprietario di revocare una condivisione attiva"""

    condivisione = condivisione_repository.get_by_id(
        db,
        condivisione_id
    )

    if condivisione is None:
        db.rollback()
        raise HTTPException(
            status_code=404,
            detail="Condivisione non trovata"
        )

    veicolo_id = condivisione.veicolo_id

    try:
        veicolo = veicolo_repository.get_by_id_for_update(
            db,
            veicolo_id
        )

        if veicolo is None:
            raise HTTPException(
                status_code=404,
                detail="Veicolo non trovato"
            )

        if veicolo.proprietario_id != utente_id:
            raise HTTPException(
                status_code=403,
                detail="Solo il proprietario può gestire le condivisioni"
            )

        condivisione = condivisione_repository.get_by_id_for_update(
            db,
            condivisione_id
        )

        if condivisione is None:
            raise HTTPException(
                status_code=404,
                detail="Condivisione non trovata"
            )

        if condivisione.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=409,
                detail="La condivisione è stata modificata"
            )

        if condivisione.stato != "ATTIVA":
            raise HTTPException(
                status_code=409,
                detail="È possibile revocare solamente una condivisione attiva"
            )

        adesso = _utc_now()

        condivisione_repository.update(
            db,
            condivisione,
            {
                "stato": "REVOCATA",
                "data_fine": adesso
            }
        )

        db.commit()
        db.refresh(condivisione)

        return condivisione

    except Exception:
        if db.in_transaction():
            db.rollback()
        raise

def ripristina_condivisione(
        db: Session,
        condivisione_id: int,
        utente_id: int
) -> Condivisione:
    """Riattiva immediatamente una condivisione revocata"""

    # 1. Recupera la condivisione per conoscere il veicolo
    condivisione = condivisione_repository.get_by_id(
        db,
        condivisione_id
    )

    if condivisione is None:
        db.rollback()
        raise HTTPException(
            status_code=404,
            detail="Condivisione non trovata"
        )

    veicolo_id = condivisione.veicolo_id

    try:
        # 2. Blocca il veicolo
        veicolo = veicolo_repository.get_by_id_for_update(
            db,
            veicolo_id
        )

        if veicolo is None:
            raise HTTPException(
                status_code=404,
                detail="Veicolo non trovato"
            )

        # 3. Verifica che l'utente sia il proprietario
        if veicolo.proprietario_id != utente_id:
            raise HTTPException(
                status_code=403,
                detail="Solo il proprietario può gestire le condivisioni"
            )

        # 4. Recupera nuovamente la condivisione con lock
        condivisione = condivisione_repository.get_by_id_for_update(
            db,
            condivisione_id
        )

        if condivisione is None:
            raise HTTPException(
                status_code=404,
                detail="Condivisione non trovata"
            )

        if condivisione.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=409,
                detail="La condivisione è stata modificata"
            )

        # 5. Controlla lo stato
        if condivisione.stato != "REVOCATA":
            raise HTTPException(
                status_code=409,
                detail="È possibile ripristinare solamente una condivisione revocata"
            )

        adesso = _utc_now()

        # 6. Controlla se il periodo per il ripristino è scaduto
        if _elimina_se_scaduta(db, condivisione, adesso):
            db.commit()
            raise HTTPException(
                status_code=404,
                detail="Il periodo disponibile per il ripristino è scaduto"
            )

        # 7. Riattiva la condivisione
        condivisione_repository.update(
            db,
            condivisione,
            {
                "stato": "ATTIVA",
                "data_inizio": adesso,
                "data_fine": None
            }
        )

        db.commit()
        db.refresh(condivisione)

        return condivisione

    except Exception:
        if db.in_transaction():
            db.rollback()
        raise