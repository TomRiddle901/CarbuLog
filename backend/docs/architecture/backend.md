# Architettura del Backend – CarbuLog

## 1. Introduzione

Il backend di CarbuLog è il componente responsabile della gestione dei dati e della logica applicativa lato server.

Espone un'API REST attraverso la quale l'applicazione Android comunica con il server. Gestisce l'autenticazione degli utenti, l'autorizzazione alle operazioni, l'accesso al database e i servizi necessari al funzionamento dell'applicazione.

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
| Alembic | Gestione delle migrazioni del database |
| Pydantic | Validazione e serializzazione dei dati |
| Pydantic Settings | Gestione delle impostazioni e delle variabili d'ambiente |
| PyJWT / python-jose | Gestione dei token JWT |
| pwdlib con Argon2 | Hash e verifica delle password |
| Pytest | Framework per i test automatici |
| HTTPX | Client HTTP utilizzato nei test |
| Docker | Containerizzazione dei servizi |
| Docker Compose | Gestione dei container e delle relative configurazioni |

## 3. Architettura generale

Il backend è organizzato secondo un'architettura a componenti separati, con responsabilità distinte.

I principali elementi sono:

- **API:** espone gli endpoint HTTP, riceve le richieste dei client e gestisce l'interazione con i servizi applicativi.
- **Core:** contiene le configurazioni, la gestione della sicurezza e le funzionalità centrali dell'applicazione.
- **Database:** gestisce la connessione al database e la configurazione di SQLAlchemy.
- **Models:** contiene i modelli ORM che rappresentano le entità del database.
- **Schemas:** contiene gli schemi Pydantic utilizzati per validare le richieste e strutturare le risposte.
- **Repositories:** gestisce le operazioni di accesso e interrogazione dei dati.
- **Services:** contiene la logica applicativa e coordina le operazioni tra repository, modelli e database.
- **Migrations:** contiene le migrazioni Alembic per mantenere lo schema del database aggiornato.
- **Tests:** contiene i test automatici per verificare il comportamento dei componenti e delle API.

La separazione delle responsabilità permette di mantenere il codice organizzato e facilita la manutenzione e l'estensione del progetto.

## 4. Comunicazione tra i componenti

L'applicazione Android comunica con il backend tramite API REST.

Il backend utilizza SQLAlchemy per accedere a MariaDB attraverso il driver PyMySQL.

Il flusso generale di una richiesta è il seguente:

1. L'applicazione Android invia una richiesta HTTP.
2. FastAPI riceve la richiesta e la inoltra all'endpoint corrispondente.
3. Le dipendenze dell'API verificano, quando necessario, l'identità dell'utente e i relativi permessi.
4. Il service esegue la logica applicativa e applica le regole del dominio.
5. Il repository gestisce le operazioni di accesso ai dati tramite SQLAlchemy.
6. SQLAlchemy comunica con MariaDB attraverso PyMySQL.
7. Il backend restituisce una risposta HTTP al client.

L'applicazione Android non accede direttamente al database: tutte le operazioni passano attraverso il backend.

## 5. Ambiente di esecuzione

Il backend e il database vengono eseguiti tramite Docker Compose.

La configurazione Docker distingue la configurazione di base da quella utilizzata durante lo sviluppo.

### 5.1 Backend

Il servizio backend utilizza un'immagine basata su Python 3.13-slim.

L'applicazione viene eseguita tramite Uvicorn, che avvia FastAPI sulla porta 8000.

Il Dockerfile copia nell'immagine il codice applicativo, le migrazioni Alembic e i file necessari alla configurazione del backend.

La configurazione principale non prevede il montaggio dei sorgenti tramite volumi.

Durante lo sviluppo viene utilizzato il file `docker-compose.override.yml`, che aggiunge i volumi per il codice applicativo, le migrazioni e i test. Inoltre, abilita l'opzione `--reload` di Uvicorn, consentendo il riavvio automatico del server quando vengono rilevate modifiche ai file.

Questa separazione permette di utilizzare una configurazione adatta allo sviluppo senza rendere dipendente l'immagine applicativa dai volumi locali.

### 5.2 Database

Il servizio database utilizza MariaDB 11.4.

I dati vengono conservati in un volume Docker denominato `mariadb_data`, in modo da mantenerli anche quando i container vengono arrestati o ricreati.

Docker Compose utilizza un controllo di stato (*healthcheck*) per verificare che MariaDB sia inizializzato e pronto a ricevere connessioni prima di avviare il backend.

Il database non espone direttamente la porta 3306 sull'host nella configurazione Compose attuale. La comunicazione avviene attraverso la rete interna di Docker.

### 5.3 Configurazione dei servizi

La configurazione Docker è suddivisa nei seguenti file:

- `Dockerfile`: definisce la costruzione dell'immagine backend.
- `docker-compose.yml`: contiene la configurazione principale dei servizi.
- `docker-compose.override.yml`: aggiunge le configurazioni specifiche per lo sviluppo locale.
- `.dockerignore`: esclude dal contesto di build i file non necessari.

La configurazione dettagliata e i relativi comandi sono descritti in `docs/architecture/docker.md`.

## 6. Accesso al database

L'accesso al database è gestito da SQLAlchemy.

La configurazione della connessione si trova in:

`app/database/session.py`

Le impostazioni dell'applicazione vengono definite in:

`app/core/config.py`

La stringa di connessione viene fornita attraverso la variabile d'ambiente `DATABASE_URL`, costruita dalla configurazione Docker utilizzando le credenziali e il nome del database.

Il modulo `session.py` definisce:

- `engine`: gestisce il motore di connessione SQLAlchemy.
- `SessionLocal`: crea le sessioni utilizzate per interagire con il database.
- `get_db()`: fornisce una sessione e ne garantisce la chiusura al termine dell'utilizzo.

La comunicazione con MariaDB utilizza il driver PyMySQL.

Le modifiche allo schema del database vengono gestite tramite Alembic, evitando di dover modificare manualmente le tabelle a ogni aggiornamento del modello dati.

## 7. API e funzionalità implementate

Il backend dispone di endpoint REST per la gestione delle funzionalità applicative.

Tra le principali funzionalità implementate rientrano:

- Registrazione, autenticazione e gestione delle sessioni utente.
- Generazione e verifica dei token JWT.
- Gestione dei veicoli.
- Gestione delle condivisioni e dei relativi permessi.
- Registrazione e gestione dei rifornimenti e delle ricariche elettriche.
- Gestione delle spese.
- Gestione degli interventi di manutenzione.
- Gestione dei promemoria.
- Verifica dello stato del backend e della connessione al database.

### 7.1 Endpoint di controllo

Il backend dispone di due endpoint dedicati alla verifica del funzionamento.

| Metodo | Endpoint | Funzione |
|---|---|---|
| GET | `/health` | Verifica che l'API sia operativa |
| GET | `/health/database` | Verifica la connessione al database |

L'endpoint `/health/database` esegue la query SQL `SELECT 1` attraverso SQLAlchemy.

Una risposta positiva conferma che il backend riesce a comunicare con MariaDB.

## 8. Sicurezza e autenticazione

La sicurezza del backend si basa su autenticazione, autorizzazione e protezione delle credenziali.

### 8.1 Gestione delle password

Le password degli utenti non vengono memorizzate in chiaro nel database.

Per la loro protezione viene utilizzato Argon2 attraverso la libreria `pwdlib`.

Durante la registrazione viene generato un hash della password, mentre durante il login viene verificata la corrispondenza tra la password inserita e l'hash memorizzato.

### 8.2 Autenticazione JWT

Il backend utilizza token JWT firmati con algoritmo HS256.

Gli access token hanno una durata configurata di 15 minuti.

Per mantenere la sessione viene utilizzato un refresh token opaco, conservato nel database sotto forma di hash SHA-256.

Il sistema supporta:

- Registrazione dell'utente.
- Login.
- Verifica dell'identità tramite access token.
- Rinnovo della sessione tramite refresh token.
- Rotazione dei refresh token.
- Logout e revoca della sessione.

### 8.3 Autorizzazione

Le operazioni protette richiedono un utente autenticato.

Il backend verifica inoltre che l'utente disponga dei permessi necessari per accedere alle risorse richieste.

Per i veicoli condivisi vengono controllati lo stato della condivisione e il ruolo assegnato all'utente.

Le regole di autorizzazione vengono applicate a livello di API e servizi applicativi.

### 8.4 Gestione delle credenziali

Le informazioni sensibili, come le password del database e il segreto utilizzato per firmare i token JWT, vengono gestite tramite variabili d'ambiente.

Il file `.env` contiene i valori utilizzati nell'ambiente locale e non deve essere pubblicato nel repository Git.

Il segreto JWT e le credenziali del database devono essere mantenuti riservati e adeguatamente protetti.

## 9. Migrazioni e test

### 9.1 Migrazioni del database

Il progetto utilizza Alembic per gestire l'evoluzione dello schema del database.

Le migrazioni si trovano nella cartella:

`migrations/versions/`

Ogni migrazione descrive le modifiche da applicare allo schema e, quando previsto, le relative operazioni di downgrade.

La versione dello schema applicata viene registrata nella tabella `alembic_version`.

### 9.2 Test automatici

Il backend utilizza Pytest per verificare il corretto funzionamento delle funzionalità implementate.

La suite comprende test relativi a:

- Servizi applicativi.
- Repository.
- Endpoint REST.
- Autenticazione e autorizzazione.
- Validazione dei dati.
- Regole di coerenza dei rifornimenti.
- Gestione degli errori e dei casi limite.

I test automatici principali utilizzano SQLite, mentre gli script di integrazione dedicati permettono di verificare anche il comportamento con MariaDB, compresi alcuni scenari di concorrenza.

## 10. Funzionalità e sviluppi futuri

L'architettura attuale costituisce la base del backend di CarbuLog.

Le successive fasi di sviluppo potranno comprendere:

- Completamento e ampliamento degli endpoint applicativi.
- Integrazione completa con l'applicazione Android.
- Implementazione delle funzionalità di sincronizzazione tra dispositivo e server.
- Ampliamento delle statistiche e dei sistemi di previsione.
- Miglioramento del sistema di distribuzione e aggiornamento del backend.
- Ampliamento dei test automatici e di integrazione.
- Ulteriori verifiche di sicurezza e ottimizzazione delle prestazioni.

## 11. Aggiornamento del documento

Questo documento deve essere aggiornato quando vengono introdotte modifiche significative all'architettura del backend, alle tecnologie utilizzate, alla struttura dei componenti o alle modalità di comunicazione tra i servizi.

**Stato del documento:** aggiornato al 22 dicembre 2026