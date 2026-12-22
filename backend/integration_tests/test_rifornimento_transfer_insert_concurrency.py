from datetime import datetime
from decimal import Decimal
from threading import Event, Thread, current_thread
from uuid import uuid4

from sqlalchemy import create_engine, delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models.alimentazione import Alimentazione
from app.models.rifornimento import Rifornimento
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.veicolo_alimentazione import VeicoloAlimentazione
from app.repositories import veicolo_repository
from app.schemas.rifornimento import RifornimentoCreate, RifornimentoUpdate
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


# Sincronizzazione dei due thread.
a_destination_lock_acquired = Event()
release_a = Event()
b_lock_attempted = Event()
b_finished = Event()

lock_attempts = {"A": [], "B": []}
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
    veicolo_a_id = None
    veicolo_b_id = None
    alimentazione_id = None
    rifornimento_a_id = None
    rifornimento_b_id = None

    thread_a = None
    thread_b = None

    get_by_id_for_update_originale = (
        veicolo_repository.get_by_id_for_update
    )

    try:
        # --------------------------------------------------
        # 1. Creazione dei dati iniziali
        # --------------------------------------------------

        with SessionLocal() as db:
            alimentazione = Alimentazione(
                nome=f"Benzina_TI_{identificativo[:8]}",
                unita_predefinita="L"
            )

            db.add(alimentazione)
            db.flush()

            utente = Utente(
                nome="Utente test trasferimento inserimento",
                email=f"transfer-insert-{identificativo}@example.test",
                password_hash="hash-fittizio-esclusivamente-per-test"
            )

            db.add(utente)
            db.flush()

            veicolo_a = Veicolo(
                proprietario_id=utente.id_utente,
                nome_personalizzato="Veicolo test A",
                marca="Marca di prova",
                modello="Modello A"
            )

            veicolo_b = Veicolo(
                proprietario_id=utente.id_utente,
                nome_personalizzato="Veicolo test B",
                marca="Marca di prova",
                modello="Modello B"
            )

            db.add_all([veicolo_a, veicolo_b])
            db.flush()

            veicolo_a_id = veicolo_a.id_veicolo
            veicolo_b_id = veicolo_b.id_veicolo

            db.add_all([
                VeicoloAlimentazione(
                    veicolo_id=veicolo_a_id,
                    alimentazione_id=alimentazione.id_alimentazione
                ),
                VeicoloAlimentazione(
                    veicolo_id=veicolo_b_id,
                    alimentazione_id=alimentazione.id_alimentazione
                )
            ])

            db.commit()

            utente_id = utente.id_utente
            alimentazione_id = alimentazione.id_alimentazione

            # Rifornimento A: veicolo A, ore 10, 50.000 km.
            rifornimento_a = rifornimento_service.crea_rifornimento(
                db,
                veicolo_a_id,
                utente_id,
                crea_dati_rifornimento(
                    alimentazione_id,
                    datetime(2026, 12, 22, 10, 0),
                    50000
                )
            )

            # Rifornimento B: veicolo B, ore 11, 51.000 km.
            rifornimento_b = rifornimento_service.crea_rifornimento(
                db,
                veicolo_b_id,
                utente_id,
                crea_dati_rifornimento(
                    alimentazione_id,
                    datetime(2026, 12, 22, 11, 0),
                    51000
                )
            )

            rifornimento_a_id = rifornimento_a.id_rifornimento
            rifornimento_b_id = rifornimento_b.id_rifornimento

        print("Dati iniziali creati.")
        print(f"Veicolo A ID: {veicolo_a_id}")
        print(f"Veicolo B ID: {veicolo_b_id}")
        print(
            f"Rifornimento A ID: {rifornimento_a_id} "
            f"- 50.000 km"
        )
        print(
            f"Rifornimento B ID: {rifornimento_b_id} "
            f"- 51.000 km"
        )

        # --------------------------------------------------
        # 2. Intercettazione dei lock
        # --------------------------------------------------

        def get_by_id_for_update_intercettato(
            db,
            veicolo_id_arg
        ):
            nome_thread = current_thread().name

            if nome_thread == "sessione-A":
                lock_attempts["A"].append(veicolo_id_arg)

                risultato = get_by_id_for_update_originale(
                    db,
                    veicolo_id_arg
                )

                # A si ferma dopo aver acquisito il lock
                # sul veicolo di destinazione.
                if veicolo_id_arg == veicolo_b_id:
                    a_destination_lock_acquired.set()

                    if not release_a.wait(timeout=20):
                        raise TimeoutError(
                            "Timeout durante la sincronizzazione di A"
                        )

                return risultato

            if nome_thread == "sessione-B":
                lock_attempts["B"].append(veicolo_id_arg)

                if veicolo_id_arg == veicolo_b_id:
                    b_lock_attempted.set()

            return get_by_id_for_update_originale(
                db,
                veicolo_id_arg
            )

        veicolo_repository.get_by_id_for_update = (
            get_by_id_for_update_intercettato
        )

        # --------------------------------------------------
        # 3. Operazioni concorrenti
        # --------------------------------------------------

        def esegui_sessione_a():
            try:
                with SessionLocal() as db:
                    results["A"] = (
                        rifornimento_service.modifica_rifornimento(
                            db,
                            veicolo_a_id,
                            rifornimento_a_id,
                            utente_id,
                            RifornimentoUpdate(
                                veicolo_id=veicolo_b_id
                            )
                        )
                    )

            except Exception as exc:
                results["A_error"] = exc

        def esegui_sessione_b():
            try:
                with SessionLocal() as db:
                    results["B"] = (
                        rifornimento_service.crea_rifornimento(
                            db,
                            veicolo_b_id,
                            utente_id,
                            crea_dati_rifornimento(
                                alimentazione_id,
                                datetime(2026, 12, 22, 10, 30),
                                49000
                            )
                        )
                    )

            except Exception as exc:
                results["B_error"] = exc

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
        # 4. Esecuzione sincronizzata
        # --------------------------------------------------

        print("\nAvvio sessione A...")
        thread_a.start()

        if not a_destination_lock_acquired.wait(timeout=10):
            raise TimeoutError(
                "La sessione A non ha acquisito il lock "
                "sul veicolo di destinazione"
            )

        print(
            "Sessione A: lock acquisito sul veicolo "
            f"{veicolo_b_id}."
        )

        print("Avvio sessione B...")
        thread_b.start()

        if not b_lock_attempted.wait(timeout=10):
            raise TimeoutError(
                "La sessione B non ha tentato di acquisire "
                "il lock sul veicolo di destinazione"
            )

        print(
            "Sessione B: tentativo di lock sul veicolo "
            f"{veicolo_b_id}."
        )

        # B non deve terminare mentre A detiene il lock.
        if b_finished.wait(timeout=0.5):
            raise AssertionError(
                "L'inserimento B è terminato mentre A "
                "deteneva il lock"
            )

        print("Sessione B: in attesa del lock, come previsto.")

        # A completa il trasferimento e rilascia i lock.
        release_a.set()

        thread_a.join(timeout=20)
        thread_b.join(timeout=20)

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
                f"Trasferimento A fallito: {results['A_error']}"
            )

        if "A" not in results:
            raise AssertionError(
                "Il trasferimento A non ha restituito un risultato"
            )

        errore_b = results.get("B_error")

        if errore_b is None:
            raise AssertionError(
                "L'inserimento B è stato accettato, "
                "ma avrebbe dovuto essere rifiutato"
            )

        if not hasattr(errore_b, "status_code"):
            raise AssertionError(
                f"Errore inatteso nella sessione B: {errore_b}"
            )

        if errore_b.status_code != 422:
            raise AssertionError(
                f"Atteso HTTP 422, ricevuto HTTP {errore_b.status_code}"
            )

        print(f"Sessione B: HTTP {errore_b.status_code}.")
        print(f"Messaggio: {errore_b.detail}")

        if "50000" not in str(errore_b.detail):
            raise AssertionError(
                "Il messaggio non riporta il chilometraggio "
                "del rifornimento precedente"
            )

        with SessionLocal() as db:
            rifornimento_a = db.get(
                Rifornimento,
                rifornimento_a_id
            )

            rifornimento_b = db.get(
                Rifornimento,
                rifornimento_b_id
            )

            if rifornimento_a.veicolo_id != veicolo_b_id:
                raise AssertionError(
                    "Il rifornimento A non risulta trasferito "
                    "sul veicolo B"
                )

            if rifornimento_b.veicolo_id != veicolo_b_id:
                raise AssertionError(
                    "Il rifornimento B iniziale è stato modificato"
                )

            if rifornimento_a.chilometraggio != 50000:
                raise AssertionError(
                    "Il chilometraggio del rifornimento A è cambiato"
                )

            if rifornimento_b.chilometraggio != 51000:
                raise AssertionError(
                    "Il chilometraggio del rifornimento B è cambiato"
                )

            conteggio = (
                db.query(Rifornimento)
                .filter(
                    Rifornimento.veicolo_id == veicolo_b_id,
                    Rifornimento.data_ora
                    == datetime(2026, 12, 22, 10, 30)
                )
                .count()
            )

            if conteggio != 0:
                raise AssertionError(
                    "L'inserimento rifiutato risulta presente "
                    "nel database"
                )

        print(
            f"Database: rifornimento A trasferito sul veicolo "
            f"{veicolo_b_id}."
        )
        print(
            "Database: rifornimento B originale invariato "
            "a 51.000 km."
        )
        print(
            "Database: nuovo inserimento non presente."
        )

        print("\nTEST SUPERATO.")

    finally:
        # Sblocca A anche in caso di errore.
        release_a.set()

        # Attende la terminazione dei thread.
        if thread_a is not None:
            thread_a.join(timeout=25)

        if thread_b is not None:
            thread_b.join(timeout=25)

        veicolo_repository.get_by_id_for_update = (
            get_by_id_for_update_originale
        )

        threads_terminati = (
            (thread_a is None or not thread_a.is_alive())
            and (thread_b is None or not thread_b.is_alive())
        )

        if not threads_terminati:
            print(
                "ATTENZIONE: un thread è ancora attivo. "
                "Pulizia dei dati non eseguita."
            )

        elif veicolo_a_id is not None and veicolo_b_id is not None:
            with SessionLocal() as db:
                db.execute(
                    delete(Rifornimento).where(
                        Rifornimento.veicolo_id.in_([
                            veicolo_a_id,
                            veicolo_b_id
                        ])
                    )
                )

                db.execute(
                    delete(VeicoloAlimentazione).where(
                        VeicoloAlimentazione.veicolo_id.in_([
                            veicolo_a_id,
                            veicolo_b_id
                        ])
                    )
                )

                db.execute(
                    delete(Veicolo).where(
                        Veicolo.id_veicolo.in_([
                            veicolo_a_id,
                            veicolo_b_id
                        ])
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
                            Alimentazione.id_alimentazione
                            == alimentazione_id
                        )
                    )

                db.commit()

            print("Dati di prova eliminati.")

        engine.dispose()


if __name__ == "__main__":
    main()