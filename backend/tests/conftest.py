
import pytest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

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

@pytest.fixture
def db():
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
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

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()