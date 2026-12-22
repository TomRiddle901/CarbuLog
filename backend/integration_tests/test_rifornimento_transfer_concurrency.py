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
a_first_lock_acquired = Event()
release_a = Event()
b_first_lock_attempted = Event()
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
                nome=f"Benzina_TR_{identificativo[:8]}",
                unita_predefinita="L"
            )

            db.add(alimentazione)
            db.flush()

            utente = Utente(
                nome="Utente test trasferimenti",
                email=f"transfer-{identificativo}@example.test",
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

            # Rifornimento A: inizialmente sul veicolo A.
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

            # Rifornimento B: inizialmente sul veicolo B.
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
            f"- veicolo {veicolo_a_id}"
        )
        print(
            f"Rifornimento B ID: {rifornimento_b_id} "
            f"- veicolo {veicolo_b_id}"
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

                # Dopo il primo lock, A resta in attesa.
                if len(lock_attempts["A"]) == 1:
                    a_first_lock_acquired.set()

                    if not release_a.wait(timeout=20):
                        raise TimeoutError(
                            "Timeout durante la sincronizzazione di A"
                        )

                return risultato

            if nome_thread == "sessione-B":
                lock_attempts["B"].append(veicolo_id_arg)

                if len(lock_attempts["B"]) == 1:
                    b_first_lock_attempted.set()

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
                        rifornimento_service.modifica_rifornimento(
                            db,
                            veicolo_b_id,
                            rifornimento_b_id,
                            utente_id,
                            RifornimentoUpdate(
                                veicolo_id=veicolo_a_id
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

        if not a_first_lock_acquired.wait(timeout=10):
            raise TimeoutError(
                "La sessione A non ha acquisito il primo lock"
            )

        print(
            "Sessione A: primo lock acquisito sul veicolo "
            f"{lock_attempts['A'][0]}."
        )

        print("Avvio sessione B...")
        thread_b.start()

        if not b_first_lock_attempted.wait(timeout=10):
            raise TimeoutError(
                "La sessione B non ha tentato il primo lock"
            )

        print(
            "Sessione B: primo tentativo di lock sul veicolo "
            f"{lock_attempts['B'][0]}."
        )

        # B non deve terminare mentre A mantiene il primo lock.
        if b_finished.wait(timeout=0.5):
            raise AssertionError(
                "La sessione B è terminata mentre A deteneva il lock"
            )

        print("Sessione B: operazione ancora in attesa, come previsto.")

        # A può proseguire e completare il trasferimento.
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

        if "B_error" in results:
            raise AssertionError(
                f"Trasferimento B fallito: {results['B_error']}"
            )

        if "A" not in results or "B" not in results:
            raise AssertionError(
                "Una delle sessioni non ha restituito un risultato"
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

            if rifornimento_b.veicolo_id != veicolo_a_id:
                raise AssertionError(
                    "Il rifornimento B non risulta trasferito "
                    "sul veicolo A"
                )

        print(
            f"Database: rifornimento A ora sul veicolo {veicolo_b_id}."
        )
        print(
            f"Database: rifornimento B ora sul veicolo {veicolo_a_id}."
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

        # Ripristina la funzione originale.
        veicolo_repository.get_by_id_for_update = (
            get_by_id_for_update_originale
        )

        # Non eliminare dati mentre un thread è ancora attivo.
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