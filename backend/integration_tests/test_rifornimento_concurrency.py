from datetime import datetime
from decimal import Decimal
from threading import Event, Thread, current_thread
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, delete, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models.alimentazione import Alimentazione
from app.models.rifornimento import Rifornimento
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.veicolo_alimentazione import VeicoloAlimentazione
from app.repositories import veicolo_repository
from app.schemas.rifornimento import RifornimentoCreate
from app.services import rifornimento_service


# Connessione esclusivamente al database di test.
database_url = make_url(settings.DATABASE_URL).set(
    database="carbulog_test"
)

engine = create_engine(
    database_url,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False
)


# Eventi per sincronizzare i due thread.
a_lock_acquired = Event()
release_a = Event()
b_lock_attempted = Event()
b_finished = Event()

results = {}


def crea_dati_rifornimento(
    alimentazione_id: int,
    data_ora: datetime,
    chilometraggio: int
) -> RifornimentoCreate:
    return RifornimentoCreate(
        data_ora=data_ora,
        tipo_alimentazione=alimentazione_id,
        importo_totale=Decimal("50.00"),
        quantita=Decimal("30.000"),
        chilometraggio=chilometraggio
    )


def main():
    identificativo = uuid4().hex

    utente_id = None
    veicolo_id = None
    alimentazione_id = None

    # Conserviamo le funzioni originali per ripristinarle.
    verifica_alimentazione_originale = (
        rifornimento_service.verifica_alimentazione
    )

    get_by_id_for_update_originale = (
        veicolo_repository.get_by_id_for_update
    )

    try:
        # --------------------------------------------------
        # 1. Preparazione dei dati isolati
        # --------------------------------------------------

        with SessionLocal() as db:
            alimentazione = Alimentazione(
                nome=f"Benzina_TEST_{identificativo}",
                unita_predefinita="L"
            )

            db.add(alimentazione)
            db.flush()

            utente = Utente(
                nome="Utente test concorrenza",
                email=f"concurrency-{identificativo}@example.test",
                password_hash="hash-fittizio-esclusivamente-per-test"
            )

            db.add(utente)
            db.flush()

            veicolo = Veicolo(
                proprietario_id=utente.id_utente,
                nome_personalizzato="Auto test concorrenza",
                marca="Marca di prova",
                modello="Modello di prova"
            )

            db.add(veicolo)
            db.flush()

            associazione = VeicoloAlimentazione(
                veicolo_id=veicolo.id_veicolo,
                alimentazione_id=alimentazione.id_alimentazione
            )

            db.add(associazione)
            db.commit()

            utente_id = utente.id_utente
            veicolo_id = veicolo.id_veicolo
            alimentazione_id = alimentazione.id_alimentazione

        print("Dati di prova creati.")
        print(f"Veicolo ID: {veicolo_id}")
        print(f"Alimentazione ID: {alimentazione_id}")

        # --------------------------------------------------
        # 2. Intercettazione dei punti di sincronizzazione
        # --------------------------------------------------

        def verifica_alimentazione_intercettata(
            db,
            veicolo_id_arg,
            alimentazione_id_arg
        ):
            risultato = verifica_alimentazione_originale(
                db,
                veicolo_id_arg,
                alimentazione_id_arg
            )

            if current_thread().name == "sessione-A":
                # A ha già acquisito il lock del veicolo.
                a_lock_acquired.set()

                # Mantiene aperta la transazione finché B
                # non ha tentato di acquisire lo stesso lock.
                if not release_a.wait(timeout=15):
                    raise TimeoutError(
                        "Timeout durante la sincronizzazione della sessione A"
                    )

            return risultato

        def get_by_id_for_update_intercettato(
            db,
            veicolo_id_arg
        ):
            if current_thread().name == "sessione-B":
                b_lock_attempted.set()

            return get_by_id_for_update_originale(
                db,
                veicolo_id_arg
            )

        rifornimento_service.verifica_alimentazione = (
            verifica_alimentazione_intercettata
        )

        veicolo_repository.get_by_id_for_update = (
            get_by_id_for_update_intercettato
        )

        # --------------------------------------------------
        # 3. Funzioni eseguite dai due thread
        # --------------------------------------------------

        def esegui_sessione_a():
            try:
                with SessionLocal() as db:
                    results["A"] = rifornimento_service.crea_rifornimento(
                        db,
                        veicolo_id,
                        utente_id,
                        crea_dati_rifornimento(
                            alimentazione_id,
                            datetime(2026, 12, 22, 10, 0),
                            50000
                        )
                    )

            except Exception as exc:
                results["A_error"] = exc

        def esegui_sessione_b():
            try:
                with SessionLocal() as db:
                    results["B"] = rifornimento_service.crea_rifornimento(
                        db,
                        veicolo_id,
                        utente_id,
                        crea_dati_rifornimento(
                            alimentazione_id,
                            datetime(2026, 12, 22, 11, 0),
                            49000
                        )
                    )

            except HTTPException as exc:
                results["B_error"] = exc

            except Exception as exc:
                results["B_unexpected_error"] = exc

            finally:
                b_finished.set()

        thread_a = Thread(
            target=esegui_sessione_a,
            name="sessione-A"
        )

        thread_b = Thread(
            target=esegui_sessione_b,
            name="sessione-B"
        )

        # --------------------------------------------------
        # 4. Esecuzione controllata della concorrenza
        # --------------------------------------------------

        print("\nAvvio sessione A...")
        thread_a.start()

        if not a_lock_acquired.wait(timeout=10):
            raise TimeoutError(
                "La sessione A non ha acquisito il lock"
            )

        print("Sessione A: lock acquisito.")

        print("Avvio sessione B...")
        thread_b.start()

        if not b_lock_attempted.wait(timeout=10):
            raise TimeoutError(
                "La sessione B non ha tentato di acquisire il lock"
            )

        print("Sessione B: tentativo di acquisizione del lock.")

        # A detiene ancora il lock: B non deve terminare.
        if b_finished.wait(timeout=0.5):
            raise AssertionError(
                "La sessione B è terminata mentre A deteneva il lock"
            )

        print("Sessione B: in attesa del lock, come previsto.")

        # A può completare il proprio inserimento e fare commit.
        release_a.set()

        thread_a.join(timeout=15)
        thread_b.join(timeout=15)

        if thread_a.is_alive() or thread_b.is_alive():
            raise TimeoutError(
                "Uno dei thread non è terminato entro il tempo previsto"
            )

        print("Sessione A: completata.")
        print("Sessione B: completata.")

        # --------------------------------------------------
        # 5. Verifica dei risultati
        # --------------------------------------------------

        if "A_error" in results:
            raise AssertionError(
                f"Il primo inserimento è fallito: {results['A_error']}"
            )

        if "A" not in results:
            raise AssertionError(
                "La sessione A non ha restituito un rifornimento"
            )

        errore_b = results.get("B_error")

        if errore_b is None:
            if "B_unexpected_error" in results:
                raise AssertionError(
                    "Errore inatteso nella sessione B: "
                    f"{results['B_unexpected_error']}"
                )

            raise AssertionError(
                "Il secondo inserimento è stato accettato, "
                "ma avrebbe dovuto essere rifiutato"
            )

        if errore_b.status_code != 422:
            raise AssertionError(
                f"Atteso HTTP 422, ricevuto HTTP {errore_b.status_code}"
            )

        print(f"Sessione B: HTTP {errore_b.status_code}.")
        print(f"Messaggio: {errore_b.detail}")

        if "50000" not in errore_b.detail:
            raise AssertionError(
                "Il messaggio non riporta il chilometraggio precedente"
            )

        with SessionLocal() as db:
            rifornimenti = db.scalars(
                select(Rifornimento).where(
                    Rifornimento.veicolo_id == veicolo_id
                )
            ).all()

            if len(rifornimenti) != 1:
                raise AssertionError(
                    f"Atteso 1 rifornimento, trovati {len(rifornimenti)}"
                )

            rifornimento = rifornimenti[0]

            if rifornimento.chilometraggio != 50000:
                raise AssertionError(
                    "Il rifornimento salvato ha un chilometraggio errato"
                )

        print("Database: presente soltanto il rifornimento valido.")
        print("\nTEST SUPERATO.")

    finally:
        # Evita di lasciare A sospesa in caso di errore.
        release_a.set()

        # Ripristina le funzioni originali.
        rifornimento_service.verifica_alimentazione = (
            verifica_alimentazione_originale
        )

        veicolo_repository.get_by_id_for_update = (
            get_by_id_for_update_originale
        )

        # --------------------------------------------------
        # 6. Pulizia dei dati creati dal test
        # --------------------------------------------------

        if veicolo_id is not None:
            with SessionLocal() as db:
                db.execute(
                    delete(Rifornimento).where(
                        Rifornimento.veicolo_id == veicolo_id
                    )
                )

                db.execute(
                    delete(VeicoloAlimentazione).where(
                        VeicoloAlimentazione.veicolo_id == veicolo_id
                    )
                )

                db.execute(
                    delete(Veicolo).where(
                        Veicolo.id_veicolo == veicolo_id
                    )
                )

                if utente_id is not None:
                    db.execute(
                        delete(Utente).where(
                            Utente.id_utente == utente_id
                        )
                    )

                if alimentazione_id is not None:
                    db.execute(
                        delete(Alimentazione).where(
                            Alimentazione.id_alimentazione == alimentazione_id
                        )
                    )

                db.commit()

            print("Dati di prova eliminati.")

        engine.dispose()


if __name__ == "__main__":
    main()