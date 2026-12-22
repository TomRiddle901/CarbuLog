import os

from logging.config import fileConfig
from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.database.base import Base

# Importazione esplicita di tutti i modelli ORM.
# Necessaria affinché SQLAlchemy registri tutte le tabelle
# all'interno di Base.metadata prima dell'autogenerazione.
from app.models.alimentazione import Alimentazione
from app.models.categoria_spesa import CategoriaSpesa
from app.models.condivisione import Condivisione
from app.models.manutenzione import Manutenzione
from app.models.promemoria import Promemoria
from app.models.rifornimento import Rifornimento
from app.models.spesa import Spesa
from app.models.utente import Utente
from app.models.veicolo import Veicolo
from app.models.veicolo_alimentazione import VeicoloAlimentazione
from app.models.sessione import Sessione

# Configurazione di Alembic
config = context.config

database_url = make_url(settings.DATABASE_URL)
database_name = os.getenv("ALEMBIC_DATABASE")

if database_name:
    database_url = database_url.set(database=database_name)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadati SQLAlchemy utilizzati per le migrazioni automatiche
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    """Esegue le migrazioni senza creare una connessione al database"""
    context.configure(
        url = database_url,
        target_metadata = target_metadata,
        literal_binds = True,
        dialect_opts = {"paramstyle": "named"},
        compare_type = True,
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrazions_online() -> None:
    """Esegue le migrazioni utilizzando una connessione al database"""

    connectable = create_engine(
        database_url,
        poolclass = pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection = connection,
            target_metadata = target_metadata,
            compare_type = True,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrazions_online()