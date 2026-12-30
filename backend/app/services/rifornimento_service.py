
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.alimentazione import Alimentazione
from app.models.veicolo_alimentazione import VeicoloAlimentazione
from app.models.rifornimento import Rifornimento
from app.schemas.rifornimento import RifornimentoCreate, RifornimentoUpdate
from app.repositories import rifornimento_repository
from app.repositories import veicolo_repository
from app.services.permissions import verifica_permesso_scrittura_veicolo


def verifica_accesso_veicolo(
    db: Session,
    veicolo_id: int,
    utente_id: int
) -> Veicolo:
    veicolo = db.scalar(
        select(Veicolo).where(Veicolo.id_veicolo == veicolo_id)
    )

    if veicolo is None:
        raise HTTPException(
            status_code=404,
            detail="Veicolo non trovato"
        )

    # Il proprietario ha sempre accesso al proprio veicolo
    if veicolo.proprietario_id == utente_id:
        return veicolo

    # Verifica che l'utente abbia una condivisione attiva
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


def verifica_alimentazione(
    db: Session,
    veicolo_id: int,
    alimentazione_id: int
) -> Alimentazione:
    alimentazione = db.scalar(
        select(Alimentazione).where(
            Alimentazione.id_alimentazione == alimentazione_id
        )
    )

    if alimentazione is None:
        raise HTTPException(
            status_code=404,
            detail="Alimentazione non trovata"
        )

    associazione = db.scalar(
        select(VeicoloAlimentazione).where(
            VeicoloAlimentazione.veicolo_id == veicolo_id,
            VeicoloAlimentazione.alimentazione_id == alimentazione_id
        )
    )

    if associazione is None:
        raise HTTPException(
            status_code=400,
            detail="Alimentazione non associata al veicolo"
        )

    return alimentazione


def verifica_coerenza_chilometraggio(
    db: Session,
    veicolo_id: int,
    data_ora,
    rifornimento_id: int,
    chilometraggio: int
) -> None:
    precedente = rifornimento_repository.get_precedente(
        db,
        veicolo_id,
        data_ora,
        rifornimento_id
    )
    successivo = rifornimento_repository.get_successivo(
        db,
        veicolo_id,
        data_ora,
        rifornimento_id
    )

    if precedente is not None and chilometraggio < precedente.chilometraggio:
        raise HTTPException(
            status_code=422,
            detail=(
                "Il chilometraggio non può essere inferiore a quello del rifornimento precedente "
                f"({precedente.chilometraggio} km)"
            )
        )

    if successivo is not None and chilometraggio > successivo.chilometraggio:
        raise HTTPException(
            status_code=422,
            detail=(
                "Il chilometraggio non può essere superiore a quello del rifornimento successivo "
                f"({successivo.chilometraggio} km)"
            )
        )


def get_rifornimenti_veicolo(
    db: Session,
    veicolo_id: int,
    utente_id: int
):
    verifica_accesso_veicolo(db, veicolo_id, utente_id)

    return rifornimento_repository.get_by_veicolo(db, veicolo_id)


def verifica_limite_decimal(
    valore: Decimal,
    limite: Decimal,
    nome_campo: str
) -> Decimal:
    if abs(valore) >= limite:
        raise HTTPException(
            status_code=422,
            detail=f"Il valore calcolato per {nome_campo} supera il limite consentito"
        )

    return valore


def calcola_prezzo_unitario(
    importo_totale: Decimal,
    quantita: Decimal
) -> Decimal:
    if quantita == 0:
        raise HTTPException(
            status_code=422,
            detail="Impossibile calcolare il prezzo unitario con quantità zero"
        )

    prezzo_unitario = (
        importo_totale / quantita
    ).quantize(
        Decimal("0.0001"),
        rounding=ROUND_HALF_UP
    )

    return verifica_limite_decimal(
        prezzo_unitario,
        Decimal("100000000"),
        "prezzo unitario"
    )


def crea_rifornimento(
        db: Session,
        veicolo_id: int,
        utente_id: int,
        dati: RifornimentoCreate
) -> Rifornimento:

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
        veicolo,
        utente_id
    )

    # Verifica l'esistenza e l'associazione dell'alimentazione
    alimentazione = verifica_alimentazione(
        db,
        veicolo_id,
        dati.tipo_alimentazione
    )

    elettrica = alimentazione.unita_predefinita == "kWh"

    # Le alimentazioni non elettriche richiedono la quantità
    if not elettrica and dati.quantita is None:
        raise HTTPException(
            status_code=422,
            detail="La quantità è obbligatoria per questa alimentazione"
        )

    # Il tipo di ricarica è ammesso solo per alimentazioni elettriche
    if not elettrica and dati.tipo_ricarica is not None:
        raise HTTPException(
            status_code=422,
            detail="Il tipo di ricarica è ammesso solo per alimentazioni elettriche"
        )

    # Se è presente la quantità, calcola il prezzo unitario
    prezzo_unitario = dati.prezzo_unitario

    if dati.quantita is not None:
        prezzo_unitario = calcola_prezzo_unitario(
            dati.importo_totale,
            dati.quantita
        )

    try:
        rifornimento = Rifornimento(
            veicolo_id=veicolo_id,
            created_by=utente_id,
            data_ora=dati.data_ora,
            tipo_alimentazione=dati.tipo_alimentazione,
            importo_totale=dati.importo_totale,
            quantita=dati.quantita,
            unita_misura=alimentazione.unita_predefinita,
            prezzo_unitario=prezzo_unitario,
            chilometraggio=dati.chilometraggio,
            km_ultimo_rifornimento=dati.km_ultimo_rifornimento,
            completamento=dati.completamento,
            metodo_pagamento=dati.metodo_pagamento,
            distributore=dati.distributore,
            indirizzo=dati.indirizzo,
            identificativo_colonnina=dati.identificativo_colonnina,
            tipo_ricarica=dati.tipo_ricarica,
            note=dati.note
        )

        rifornimento_repository.create(db, rifornimento)

        verifica_coerenza_chilometraggio(
            db,
            veicolo_id,
            rifornimento.data_ora,
            rifornimento.id_rifornimento,
            rifornimento.chilometraggio
        )

        db.commit()
        db.refresh(rifornimento)

        return rifornimento

    except Exception:
        db.rollback()
        raise


def modifica_rifornimento(
    db: Session,
    veicolo_id: int,
    rifornimento_id: int,
    utente_id: int,
    dati: RifornimentoUpdate
) -> Rifornimento:
    # Verifica l'accesso al veicolo di origine
    verifica_accesso_veicolo(
        db,
        veicolo_id,
        utente_id
    )

    rifornimento = rifornimento_repository.get_by_id(
        db,
        rifornimento_id
    )

    if rifornimento is None or rifornimento.veicolo_id != veicolo_id:
        raise HTTPException(
            status_code=404,
            detail="Rifornimento non trovato"
        )

    dati_modifica = dati.model_dump(exclude_unset=True)

    # Determina il veicolo di destinazione
    veicolo_destinazione_id = dati_modifica.get(
        "veicolo_id",
        veicolo_id
    )

    # Determina l'alimentazione finale
    alimentazione_id = dati_modifica.get(
        "tipo_alimentazione",
        rifornimento.tipo_alimentazione
    )

    try:
        # Acquisisce i lock sui veicoli in ordine di ID
        # Acquisisce i lock sui veicoli in ordine di ID
        veicoli_bloccati = {}

        for id_veicolo in sorted({
            veicolo_id,
            veicolo_destinazione_id
        }):
            veicolo_bloccato = veicolo_repository.get_by_id_for_update(
                db,
                id_veicolo
            )

            if veicolo_bloccato is None:
                raise HTTPException(
                    status_code=404,
                    detail="Veicolo non trovato"
                )

            veicoli_bloccati[id_veicolo] = veicolo_bloccato

            if veicolo_bloccato is None:
                raise HTTPException(
                    status_code=404,
                    detail="Veicolo non trovato"
                )

        # Ricontrolla i permessi dopo l'acquisizione dei lock
        verifica_permesso_scrittura_veicolo(
            db,
            veicoli_bloccati[veicolo_destinazione_id],
            utente_id
        )

        # Ricarica il rifornimento dopo aver acquisito i lock
        rifornimento = rifornimento_repository.get_by_id(
            db,
            rifornimento_id
        )

        if rifornimento is None:
            raise HTTPException(
                status_code=409,
                detail="Il rifornimento è stato modificato da un'altra operazione"
            )

        # Forza il recupero dei valori aggiornati dal database
        db.refresh(rifornimento)

        if rifornimento.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=409,
                detail="Il rifornimento è stato modificato da un'altra operazione"
            )

        # Ricontrolla i permessi sul record aggiornato
        # Verifica i permessi sul veicolo di origine
        verifica_permesso_scrittura_veicolo(
            db,
            veicoli_bloccati[veicolo_id],
            utente_id,
            rifornimento.created_by
        )

        # Verifica i permessi sul veicolo di destinazione
        verifica_permesso_scrittura_veicolo(
            db,
            veicoli_bloccati[veicolo_destinazione_id],
            utente_id
        )

        # Determina l'alimentazione dopo aver recuperato i dati aggiornati
        alimentazione_id = dati_modifica.get(
            "tipo_alimentazione",
            rifornimento.tipo_alimentazione
        )

        # Verifica che l'alimentazione sia associata al veicolo di destinazione
        alimentazione = verifica_alimentazione(
            db,
            veicolo_destinazione_id,
            alimentazione_id
        )

        elettrica = alimentazione.unita_predefinita == "kWh"

        # Determina i valori finali dei campi
        quantita = dati_modifica.get(
            "quantita",
            rifornimento.quantita
        )

        importo_totale = dati_modifica.get(
            "importo_totale",
            rifornimento.importo_totale
        )

        prezzo_unitario = dati_modifica.get(
            "prezzo_unitario",
            rifornimento.prezzo_unitario
        )

        tipo_ricarica = dati_modifica.get(
            "tipo_ricarica",
            rifornimento.tipo_ricarica
        )

        # Le alimentazioni non elettriche richiedono la quantità
        if not elettrica and quantita is None:
            raise HTTPException(
                status_code=422,
                detail="La quantità è obbligatoria per questa alimentazione"
            )

        # Il tipo di ricarica è ammesso solo per alimentazioni elettriche
        if not elettrica and tipo_ricarica is not None:
            if "tipo_ricarica" in dati_modifica:
                raise HTTPException(
                    status_code=422,
                    detail="Il tipo di ricarica è ammesso solo per alimentazioni elettriche"
                )

            # Se il rifornimento diventa non elettrico,
            # elimina il precedente tipo di ricarica
            tipo_ricarica = None

        # Ricalcoli economici
        ha_importo = "importo_totale" in dati_modifica
        ha_quantita = "quantita" in dati_modifica
        ha_prezzo = "prezzo_unitario" in dati_modifica

        # Importo totale e quantità prevalgono sul prezzo unitario
        if (
            ha_importo
            and ha_quantita
            and importo_totale is not None
            and quantita is not None
        ):
            prezzo_unitario = calcola_prezzo_unitario(
                importo_totale,
                quantita
            )

        # Prezzo unitario e quantità determinano l'importo totale
        elif (
            ha_prezzo
            and ha_quantita
            and prezzo_unitario is not None
            and quantita is not None
        ):
            if quantita == 0:
                raise HTTPException(
                    status_code=422,
                    detail="Impossibile calcolare l'importo totale con quantità zero"
                )

            importo_totale = (
                prezzo_unitario * quantita
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )

            importo_totale = verifica_limite_decimal(
                importo_totale,
                Decimal("10000000000"),
                "importo totale"
            )

        # Aggiorna i campi derivati
        dati_modifica["veicolo_id"] = veicolo_destinazione_id
        dati_modifica["tipo_alimentazione"] = alimentazione_id
        dati_modifica["unita_misura"] = alimentazione.unita_predefinita
        dati_modifica["tipo_ricarica"] = tipo_ricarica

        # Salva i valori ricalcolati
        if (
            (ha_importo and ha_quantita)
            or (ha_prezzo and ha_quantita)
        ):
            dati_modifica["importo_totale"] = importo_totale
            dati_modifica["prezzo_unitario"] = prezzo_unitario

        rifornimento_repository.update(
            db,
            rifornimento,
            dati_modifica
        )

        verifica_coerenza_chilometraggio(
            db,
            rifornimento.veicolo_id,
            rifornimento.data_ora,
            rifornimento.id_rifornimento,
            rifornimento.chilometraggio
        )

        db.commit()
        db.refresh(rifornimento)

        return rifornimento

    except Exception:
        db.rollback()
        raise


def elimina_rifornimento(
    db: Session,
    veicolo_id: int,
    rifornimento_id: int,
    utente_id: int
) -> None:
    # Verifica iniziale dell'accesso al veicolo
    verifica_accesso_veicolo(
        db,
        veicolo_id,
        utente_id
    )

    try:
        # Blocca il veicolo per coordinare l'eliminazione
        # con creazioni e modifiche concorrenti
        veicolo = veicolo_repository.get_by_id_for_update(
            db,
            veicolo_id
        )

        if veicolo is None:
            raise HTTPException(
                status_code=404,
                detail="Veicolo non trovato"
            )

        # Recupera il rifornimento dopo aver acquisito il lock
        rifornimento = rifornimento_repository.get_by_id(
            db,
            rifornimento_id
        )

        if rifornimento is None:
            raise HTTPException(
                status_code=404,
                detail="Rifornimento non trovato"
            )

        # Aggiorna i dati dell'istanza dalla base dati
        db.refresh(rifornimento)

        if rifornimento.veicolo_id != veicolo_id:
            raise HTTPException(
                status_code=404,
                detail="Rifornimento non trovato"
            )

        # Verifica i permessi di eliminazione sul rifornimento
        verifica_permesso_scrittura_veicolo(
            db,
            veicolo,
            utente_id,
            rifornimento.created_by
        )

        rifornimento_repository.delete(
            db,
            rifornimento
        )

        db.commit()

    except Exception:
        db.rollback()
        raise