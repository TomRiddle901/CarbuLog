import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET", "chiave-segreta-esclusivamente-per-i-test")

import pytest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fastapi.testclient import TestClient

from app.database.base import Base

# Import esplicito di tutti i modelli per registrare le tabelle.
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.condivisione import Condivisione
from app.models.alimentazione import Alimentazione
from app.models.veicolo_alimentazione import VeicoloAlimentazione
from app.models.rifornimento import Rifornimento
from app.models.categoria_spesa import CategoriaSpesa
from app.models.spesa import Spesa
from app.models.manutenzione import Manutenzione
from app.models.promemoria import Promemoria
from app.models.sessione import Sessione


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        echo=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        # Disabilita la gestione automatica delle transazioni
        # da parte del driver SQLite.
        connection.isolation_level = None

        connection.create_collation(
            "utf8mb4_uca1400_as_ci",
            lambda a, b: (
                (a.casefold() > b.casefold())
                - (a.casefold() < b.casefold())
            )
        )

        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    @event.listens_for(engine, "begin")
    def begin_transaction(connection):
        # Avvia esplicitamente una transazione SQLite.
        connection.exec_driver_sql("BEGIN")

    Base.metadata.create_all(bind=engine)

    connection = engine.connect()
    transaction = connection.begin()

    TestingSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        join_transaction_mode="create_savepoint"
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        engine.dispose()


@pytest.fixture
def client(db):
    from app.main import app
    from app.database.session import get_db

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)