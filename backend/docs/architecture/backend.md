# Architettura del Backend – CarbuLog

## 1. Introduzione

Il backend di CarbuLog è il componente responsabile della gestione dei dati e della logica applicativa lato server.

Espone un'API REST attraverso la quale l'applicazione Android può comunicare con il server. Il backend gestisce l'accesso al database e fornisce i servizi necessari all'applicazione.

L'architettura è progettata per essere modulare, manutenibile e predisposta a successive estensioni.

## 2. Tecnologie utilizzate

| Tecnologia | Funzione |
|---|---|
| Python 3.13 | Linguaggio di programmazione |
| FastAPI | Framework per la realizzazione delle API REST |
| Uvicorn | Server ASGI per eseguire FastAPI |
| SQLAlchemy 2 | ORM e gestione dell'accesso ai dati |
| PyMySQL | Driver per la comunicazione con MariaDB |
| MariaDB 11.4 | Database relazionale |
| Docker | Containerizzazione dei servizi |
| Docker Compose | Gestione dei container e delle relative configurazioni |
| Pydantic Settings | Gestione delle impostazioni e delle variabili d'ambiente |

## 3. Architettura generale

Il backend è organizzato secondo un'architettura a componenti separati.

I principali elementi sono:

- **API:** espone gli endpoint HTTP e gestisce le richieste dei client.
- **Core:** contiene le configurazioni e le funzionalità centrali dell'applicazione.
- **Database:** gestisce la connessione al database e la configurazione di SQLAlchemy.
- **Models:** contiene i modelli ORM che rappresentano le entità del database.
- **Schemas:** contiene gli schemi per la validazione e la serializzazione dei dati.
- **Repositories:** è destinato alla gestione delle operazioni di accesso ai dati.
- **Services:** è destinato alla logica applicativa.

Al momento, alcune di queste componenti sono state predisposte a livello di struttura, ma non sono ancora state implementate completamente.

## 4. Comunicazione tra i componenti

L'applicazione Android comunica con il backend tramite API REST.

Il backend utilizza SQLAlchemy per accedere a MariaDB attraverso il driver PyMySQL.

Il flusso generale di comunicazione previsto è:

1. L'applicazione Android invia una richiesta HTTP.
2. FastAPI riceve e gestisce la richiesta.
3. La logica applicativa elabora i dati.
4. SQLAlchemy gestisce l'accesso al database.
5. PyMySQL comunica con MariaDB.
6. Il backend restituisce una risposta HTTP all'applicazione Android.

L'applicazione Android non accede direttamente al database: tutte le operazioni passano attraverso il backend.

## 5. Ambiente di esecuzione

Il backend viene eseguito tramite Docker Compose.

Sono previsti due servizi principali:

### 5.1 Backend

Il servizio backend utilizza un'immagine basata su Python 3.13.

L'applicazione viene eseguita tramite Uvicorn, che avvia FastAPI sulla porta 8000.

Durante lo sviluppo, il codice sorgente viene montato nel container tramite un volume Docker, consentendo di rilevare le modifiche senza ricostruire continuamente l'immagine.

### 5.2 Database

Il servizio database utilizza MariaDB 11.4.

I dati vengono conservati in un volume Docker denominato `mariadb_data`, in modo da mantenerli anche quando i container vengono arrestati o ricreati.

Docker Compose utilizza un controllo di stato (*healthcheck*) per verificare che MariaDB sia inizializzato e pronto a ricevere connessioni prima di avviare il backend.

## 6. Accesso al database

L'accesso al database è gestito da SQLAlchemy.

La configurazione della connessione si trova in:

`app/database/session.py`

La stringa di connessione viene letta dalle impostazioni definite in:

`app/core/config.py`

Le credenziali e i parametri di connessione vengono forniti tramite variabili d'ambiente.

Il modulo `session.py` definisce:

- `engine`: gestisce il motore di connessione SQLAlchemy.
- `SessionLocal`: crea le sessioni utilizzate per interagire con il database.
- `get_db()`: fornisce una sessione e ne garantisce la chiusura al termine dell'utilizzo.

La comunicazione con MariaDB utilizza il driver PyMySQL.

## 7. Endpoint di controllo

Il backend dispone attualmente di due endpoint dedicati alla verifica del funzionamento.

| Metodo | Endpoint | Funzione |
|---|---|---|
| GET | `/health` | Verifica che l'API sia operativa |
| GET | `/health/database` | Verifica la connessione al database |

L'endpoint `/health/database` esegue la query SQL `SELECT 1` attraverso SQLAlchemy.

Una risposta positiva conferma che il backend riesce a comunicare con MariaDB.

## 8. Sicurezza e configurazione

Le informazioni sensibili, come le password del database, vengono gestite tramite variabili d'ambiente.

Il file `.env` contiene i valori utilizzati nell'ambiente locale e non deve essere pubblicato nel repository Git.

Il file `.env.example` fornisce un modello delle variabili necessarie alla configurazione dell'ambiente.

La configurazione Docker permette di separare i servizi e le rispettive responsabilità.

Le funzionalità di autenticazione, autorizzazione e protezione degli endpoint saranno documentate e implementate nelle successive fasi di sviluppo.

## 9. Funzionalità pianificate

Le seguenti componenti sono previste nell'architettura, ma non risultano ancora implementate completamente:

- Configurazione e utilizzo di Alembic per le migrazioni del database.
- Modelli ORM delle entità applicative.
- Repository per l'accesso ai dati.
- Servizi per la gestione della logica applicativa.
- Schemi Pydantic per la validazione delle richieste e delle risposte.
- Endpoint REST per la gestione delle funzionalità di CarbuLog.
- Sistema di autenticazione e autorizzazione tramite JWT.
- Test automatici tramite Pytest e HTTPX.

## 10. Aggiornamento del documento

Questo documento deve essere aggiornato quando vengono introdotte modifiche significative all'architettura del backend, alle tecnologie utilizzate o alle modalità di comunicazione tra i componenti.

**Stato del documento:** prima versione – 11 dicembre 2026.