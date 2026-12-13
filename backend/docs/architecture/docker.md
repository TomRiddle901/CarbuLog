# Configurazione Docker – CarbuLog

## 1. Introduzione

Il backend di CarbuLog e il database MariaDB vengono eseguiti tramite Docker e Docker Compose.

Questa scelta permette di isolare i servizi, gestire le rispettive dipendenze e mantenere un ambiente di sviluppo riproducibile.

La configurazione attuale comprende due container:

- `carbulog-backend`: esegue l'applicazione FastAPI.
- `carbulog-database`: esegue il database MariaDB.

## 2. Docker Compose

Il file di configurazione si trova in:

`backend/docker-compose.yml`

Docker Compose definisce i servizi, le porte, i volumi, le variabili d'ambiente e le dipendenze tra i container.

### 2.1 Servizio Backend

Il servizio `backend` costruisce la propria immagine utilizzando il Dockerfile presente nella cartella `backend`.

Configurazione principale:

| Proprietà | Valore | Descrizione |
|---|---|---|
| Nome container | `carbulog-backend` | Nome assegnato al container |
| Porta | `8000:8000` | Pubblicazione della porta dell'API |
| Riavvio | `unless-stopped` | Riavvio automatico, salvo arresto manuale |
| Volume | `./app:/app/app` | Montaggio del codice sorgente |
| Dipendenza | `database` | Attende che MariaDB sia pronto |

La porta 8000 viene utilizzata da Uvicorn per esporre l'API FastAPI.

Il volume permette di modificare il codice sorgente durante lo sviluppo senza dover ricostruire continuamente l'immagine.

### 2.2 Servizio Database

Il servizio `database` utilizza l'immagine ufficiale:

`mariadb:11.4`

Configurazione principale:

| Proprietà | Valore | Descrizione |
|---|---|---|
| Nome container | `carbulog-database` | Nome assegnato al container |
| Immagine | `mariadb:11.4` | Immagine del database |
| Porta interna | `3306` | Porta utilizzata da MariaDB |
| Riavvio | `unless-stopped` | Riavvio automatico |
| Volume | `mariadb_data` | Persistenza dei dati |

La porta 3306 non viene pubblicata direttamente sull'host: il database è raggiungibile dagli altri servizi attraverso la rete interna di Docker Compose.

### 2.3 Dipendenza tra i servizi

Il backend utilizza la proprietà `depends_on` con la condizione:

`condition: service_healthy`

Questo significa che Docker Compose attende che il controllo di stato (*healthcheck*) del database abbia esito positivo prima di avviare il backend.

Il controllo utilizza il comando:

`healthcheck.sh --connect --innodb_initialized`

Con questa verifica si controlla che MariaDB sia inizializzato e pronto a ricevere connessioni.

## 3. Dockerfile

Il file si trova in:

`backend/Dockerfile`

### 3.1 Immagine di base

L'immagine utilizzata è:

`python:3.13-slim`

Si tratta di una variante alleggerita di Python 3.13, utilizzata per ridurre le dimensioni dell'immagine.

### 3.2 Directory di lavoro

La directory di lavoro all'interno del container è:

`/app`

### 3.3 Variabili d'ambiente

Sono definite due variabili:

- `PYTHONDONTWRITEBYTECODE=1`: evita la generazione dei file `.pyc`.
- `PYTHONUNBUFFERED=1`: rende immediata la visualizzazione dell'output di Python, facilitando la consultazione dei log.

### 3.4 Installazione delle dipendenze

Il Dockerfile copia `requirements.txt` nell'immagine e installa le dipendenze tramite:

`pip install --no-cache-dir -r requirements.txt`

Successivamente copia il codice sorgente della cartella `app` all'interno dell'immagine.

### 3.5 Avvio dell'applicazione

Il container avvia Uvicorn con il comando:

`uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`

L'opzione `--host 0.0.0.0` permette al server di ricevere connessioni dall'esterno del container.

L'opzione `--reload` abilita il riavvio automatico dell'applicazione quando vengono rilevate modifiche al codice. È utilizzata nell'ambiente di sviluppo e dovrà essere rivalutata per la configurazione di produzione.

## 4. Variabili d'ambiente

Le variabili d'ambiente sono definite nel file:

`backend/.env`

Il modello di configurazione è disponibile in:

`backend/.env.example`

Le variabili attualmente utilizzate sono:

| Variabile | Funzione |
|---|---|
| `MARIADB_ROOT_PASSWORD` | Password dell'utente amministratore MariaDB |
| `MARIADB_DATABASE` | Nome del database da inizializzare |
| `MARIADB_USER` | Nome dell'utente applicativo |
| `MARIADB_PASSWORD` | Password dell'utente applicativo |

Il file `.env` non deve essere inserito nel repository Git perché contiene informazioni riservate.

Il file `.env.example` può essere versionato perché rappresenta un modello di configurazione. I valori di esempio presenti sono destinati esclusivamente allo sviluppo e non devono essere utilizzati in produzione.

## 5. Connessione tra Backend e Database

Il backend utilizza la variabile `DATABASE_URL`, costruita da Docker Compose utilizzando le variabili definite nel file `.env`.

La stringa di connessione segue questo formato:

`mysql+pymysql://utente:password@database:3306/nome_database`

I suoi componenti sono:

- `mysql+pymysql`: identifica il database MySQL/MariaDB e il driver PyMySQL.
- `utente`: nome dell'utente del database.
- `password`: password dell'utente.
- `database`: nome del servizio Docker Compose utilizzato come hostname.
- `3306`: porta interna di MariaDB.
- `nome_database`: database a cui collegarsi.

Il nome `database` viene risolto automaticamente attraverso la rete interna creata da Docker Compose.

## 6. Persistenza dei dati

Il database utilizza un volume Docker denominato:

`mariadb_data`

Il volume viene montato nella directory:

`/var/lib/mysql`

Questa configurazione permette di conservare i dati anche quando i container vengono arrestati, eliminati o ricreati.

La persistenza del volume non sostituisce un sistema di backup: i dati devono essere comunque protetti attraverso procedure dedicate.

## 7. File .dockerignore

Il file `backend/.dockerignore` definisce quali file e directory escludere dal contesto di build Docker.

Attualmente esclude:

- `.venv/`
- `__pycache__/`
- `*.py[cod]`
- `.pytest_cache/`
- `.env`
- `.git/`
- `.idea/`
- `.vscode/`
- `tests/`
- `migrations/`

Queste esclusioni evitano di trasferire nell'immagine file temporanei, configurazioni riservate e strumenti non necessari all'esecuzione corrente.

Quando verranno integrate le migrazioni Alembic e i test automatici, sarà necessario rivalutare le esclusioni di `migrations/` e `tests/` in base alle modalità di esecuzione scelte.

## 8. Comandi principali

I comandi Docker Compose devono essere eseguiti dalla cartella `backend`.

Avvio e costruzione dei container:

`sudo docker compose up --build -d`

Visualizzazione dello stato:

`sudo docker compose ps`

Consultazione dei log:

`sudo docker compose logs`

Consultazione dei log del backend:

`sudo docker compose logs -f backend`

Arresto dei servizi:

`sudo docker compose down`

L'arresto dei container tramite `docker compose down` non elimina il volume nominato `mariadb_data`.

**Attenzione:** il comando `sudo docker compose down -v` elimina anche i volumi dichiarati nel progetto e può comportare la perdita dei dati del database.

## 9. Sicurezza e produzione

La configurazione attuale è destinata allo sviluppo.

Prima di un eventuale utilizzo in produzione sarà necessario:

- Utilizzare password robuste e univoche.
- Non distribuire il file `.env`.
- Rivedere l'esposizione delle porte sull'host.
- Disabilitare `--reload`.
- Valutare una configurazione dedicata per la gestione dei log.
- Predisporre backup periodici del database.
- Configurare HTTPS e le opportune misure di sicurezza dell'API.

## 10. Aggiornamento del documento

Il documento deve essere aggiornato quando cambiano la configurazione Docker, le immagini utilizzate, i servizi, i volumi, le porte o le modalità di esecuzione del backend.

**Stato del documento:** prima versione – 11 dicembre 2026.