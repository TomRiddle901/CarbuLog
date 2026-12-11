# Gestione del Database con SQLAlchemy – CarbuLog

## 1. Introduzione

CarbuLog utilizza SQLAlchemy 2 come ORM (Object Relational Mapper) per gestire la comunicazione tra il backend Python e il database MariaDB.

SQLAlchemy permette di interagire con il database attraverso oggetti Python, mantenendo separata la logica applicativa dalle operazioni di accesso ai dati.

La comunicazione con MariaDB avviene attraverso il driver PyMySQL.

## 2. Tecnologie utilizzate

| Tecnologia | Funzione |
|---|---|
| SQLAlchemy 2 | ORM e gestione delle connessioni |
| PyMySQL | Driver Python per MySQL/MariaDB |
| Pydantic Settings | Gestione della configurazione |
| MariaDB 11.4 | Database relazionale |

## 3. Organizzazione dei file

La configurazione del database è suddivisa nei seguenti file:

```text
app/
├── core/
│   └── config.py
└── database/
    ├── base.py
    └── session.py
```

Ogni file ha una responsabilità specifica:

- `config.py`: gestisce le impostazioni dell'applicazione.
- `base.py`: definisce la classe base dei modelli ORM.
- `session.py`: configura il motore SQLAlchemy e la gestione delle sessioni.

## 4. Configurazione dell'applicazione

File: `app/core/config.py`

La configurazione viene gestita tramite Pydantic Settings.

La classe `Settings` definisce le impostazioni necessarie al funzionamento dell'applicazione.

Attualmente è dichiarata la variabile:

`DATABASE_URL`

Questa variabile contiene la stringa di connessione al database.

La configurazione utilizza:

- `env_file=".env"`: indica il file dal quale leggere le variabili d'ambiente, quando disponibile.
- `env_file_encoding="utf-8"`: specifica la codifica del file.
- `extra="ignore"`: ignora le variabili aggiuntive non dichiarate nella classe `Settings`.

L'oggetto `settings` rappresenta l'istanza condivisa della configurazione.

## 5. Classe base dei modelli ORM

File: `app/database/base.py`

La classe `Base` eredita da:

`sqlalchemy.orm.DeclarativeBase`

Questa classe costituisce la base comune per i modelli ORM dell'applicazione.

I futuri modelli, come `Utente`, `Veicolo` e `Condivisione`, utilizzeranno questa classe come punto di partenza.

La classe base consente a SQLAlchemy di raccogliere le informazioni sulle tabelle e sulle relative strutture.

Al momento è stata definita la classe base, ma i modelli applicativi non sono ancora stati implementati.

## 6. Motore SQLAlchemy

File: `app/database/session.py`

Il motore SQLAlchemy viene creato attraverso:

`create_engine()`

Il motore rappresenta il componente responsabile della gestione delle connessioni al database.

La configurazione attuale utilizza:

`pool_pre_ping=True`

Questa opzione verifica che una connessione recuperata dal pool sia ancora valida prima di utilizzarla.

Il motore utilizza la stringa `DATABASE_URL` definita nelle impostazioni dell'applicazione.

## 7. Gestione delle sessioni

La creazione delle sessioni viene gestita tramite:

`sessionmaker()`

Nel progetto viene definita la variabile:

`SessionLocal`

Questa rappresenta una factory utilizzata per creare nuove sessioni SQLAlchemy.

La configurazione attuale prevede:

| Parametro | Valore | Funzione |
|---|---|---|
| `bind` | `engine` | Collega le sessioni al motore SQLAlchemy |
| `autoflush` | `False` | Disabilita il flush automatico prima delle query |
| `autocommit` | `False` | Disabilita il commit automatico delle transazioni |

Le operazioni che modificano i dati dovranno quindi gestire esplicitamente il flush e il commit delle transazioni.

## 8. Dipendenza get_db()

La funzione `get_db()` fornisce una sessione SQLAlchemy alle operazioni che ne hanno bisogno.

La funzione segue questo procedimento:

1. Crea una nuova sessione tramite `SessionLocal()`.
2. Restituisce la sessione attraverso `yield`.
3. Al termine dell'utilizzo, esegue `db.close()` nel blocco `finally`.

Il blocco `finally` garantisce la chiusura della sessione anche quando durante l'elaborazione si verifica un errore.

In FastAPI la funzione viene utilizzata attraverso il sistema delle dipendenze, tramite `Depends(get_db)`.

Questo permette agli endpoint di ricevere una sessione senza doverla creare e chiudere manualmente.

## 9. Verifica della connessione

La connessione tra FastAPI, SQLAlchemy e MariaDB è stata verificata attraverso l'endpoint:

`GET /health/database`

L'endpoint esegue la query:

```sql
SELECT 1;
```

L'esecuzione avviene attraverso una sessione SQLAlchemy.

Risposta ottenuta durante il test:

```json
{
    "status": "ok",
    "database": "connected",
    "test_query": 1
}
```

Il risultato conferma che il backend riesce a stabilire una connessione con MariaDB ed eseguire una query SQL.

## 10. Dipendenze Python

Le librerie necessarie sono dichiarate nel file `requirements.txt`.

Le principali dipendenze relative al database sono:

- `sqlalchemy`: ORM e gestione delle sessioni.
- `pymysql`: driver per la connessione a MariaDB.
- `alembic`: strumento previsto per la gestione delle migrazioni.

Sono inoltre presenti FastAPI, Uvicorn, Pydantic Settings e le librerie necessarie alle funzionalità future.

## 11. Funzionalità pianificate

Le seguenti funzionalità non sono ancora state implementate completamente:

- Modelli ORM delle entità applicative.
- Relazioni tra le entità.
- Repository per separare le operazioni di accesso ai dati.
- Gestione completa delle transazioni.
- Configurazione e utilizzo di Alembic.
- Test automatici delle operazioni sul database.

## 12. Aggiornamento del documento

Il documento deve essere aggiornato quando vengono modificate la configurazione SQLAlchemy, la gestione delle sessioni, la classe base ORM o le modalità di connessione al database.

**Stato del documento:** prima versione – 11 dicembre 2026.