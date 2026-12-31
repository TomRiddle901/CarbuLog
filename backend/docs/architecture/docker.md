# Configurazione Docker – CarbuLog

## 1. Introduzione

Il backend di CarbuLog e il database MariaDB vengono eseguiti tramite Docker e Docker Compose.

Questa scelta permette di isolare i servizi, gestire le rispettive dipendenze e mantenere un ambiente di sviluppo riproducibile, separando la configurazione principale da quella destinata allo sviluppo locale.

La configurazione comprende due servizi:

- `carbulog-backend`: esegue l'applicazione FastAPI.
- `carbulog-database`: esegue il database MariaDB.

Il progetto utilizza due file Docker Compose:

- `docker-compose.yml`: configurazione principale dei servizi.
- `docker-compose.override.yml`: configurazione aggiuntiva caricata automaticamente durante lo sviluppo locale.

La configurazione principale costituisce la base per l'esecuzione dei servizi. Per un utilizzo effettivo in produzione sono comunque necessarie ulteriori verifiche e misure di sicurezza.

## 2. Docker Compose

I file di configurazione si trovano nella cartella:

`backend/`

### 2.1 Configurazione principale

Il file `docker-compose.yml` definisce i servizi, le porte, le variabili d'ambiente, i volumi e le dipendenze tra i container.

La configurazione principale non monta direttamente il codice sorgente o i test dal computer host.

Questo permette di utilizzare l'immagine Docker costruita a partire dal Dockerfile, nella quale sono già inclusi i componenti necessari all'esecuzione dell'applicazione.

### 2.2 Servizio Backend

Il servizio `backend` costruisce la propria immagine utilizzando il Dockerfile presente nella cartella `backend`.

Configurazione principale:

| Proprietà | Valore | Descrizione |
|---|---|---|
| Nome container | `carbulog-backend` | Nome assegnato al container |
| Porta | `8000:8000` | Pubblicazione della porta dell'API |
| Riavvio | `unless-stopped` | Riavvio automatico, salvo arresto manuale |
| Immagine | Costruita localmente | Contiene applicazione e dipendenze |
| Dipendenza | `database` | Attende che MariaDB sia pronto |

La porta 8000 viene utilizzata da Uvicorn per esporre l'API FastAPI.

La configurazione principale non prevede volumi di sviluppo per il backend. Il codice applicativo e le migrazioni vengono inclusi nell'immagine durante la fase di build.

### 2.3 Servizio Database

Il servizio `database` utilizza l'immagine ufficiale:

`mariadb:11.4`

Configurazione principale:

| Proprietà | Valore | Descrizione |
|---|---|---|
| Nome container | `carbulog-database` | Nome assegnato al container |
| Immagine | `mariadb:11.4` | Immagine del database |
| Porta interna | `3306` | Porta utilizzata da MariaDB |
| Riavvio | `unless-stopped` | Riavvio automatico |
| Volume logico | `mariadb_data` | Persistenza dei dati |

La porta 3306 non viene pubblicata direttamente sull'host: il database è raggiungibile dagli altri servizi attraverso la rete interna di Docker Compose.

### 2.4 Dipendenza tra i servizi

Il backend utilizza la proprietà `depends_on` con la condizione:

`condition: service_healthy`

Questo significa che Docker Compose attende che il controllo di stato (*healthcheck*) del database abbia esito positivo prima di avviare il backend.

Il controllo utilizza il comando:

`healthcheck.sh --connect --innodb_initialized`

Con questa verifica si controlla che MariaDB sia inizializzato e pronto a ricevere connessioni.

### 2.5 Configurazione di sviluppo

Il file:

`backend/docker-compose.override.yml`

contiene le impostazioni aggiuntive utilizzate nell'ambiente di sviluppo locale.

Docker Compose carica automaticamente questo file quando viene eseguito dalla cartella `backend`, insieme al file principale `docker-compose.yml`.

La configurazione aggiuntiva prevede:

| Volume | Destinazione | Funzione |
|---|---|---|
| `./app` | `/app/app` | Montaggio del codice sorgente |
| `./migrations` | `/app/migrations` | Montaggio delle migrazioni |
| `./tests` | `/app/tests` | Disponibilità dei test automatici |

Il montaggio dei volumi permette di modificare i file sul computer host senza dover ricostruire continuamente l'immagine Docker.

La configurazione di sviluppo sostituisce inoltre il comando di avvio del container con Uvicorn in modalità:

`--reload`

In questo modo l'applicazione viene riavviata automaticamente quando vengono rilevate modifiche al codice.

I test automatici sono disponibili nel container di sviluppo attraverso il volume dedicato. Non vengono copiati nell'immagine costruita dal Dockerfile.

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

Sono definite tre variabili:

- `PYTHONDONTWRITEBYTECODE=1`: evita la generazione dei file `.pyc`.
- `PYTHONUNBUFFERED=1`: rende immediata la visualizzazione dell'output di Python, facilitando la consultazione dei log.
- `PYTHONPATH=/app`: aggiunge la directory `/app` ai percorsi di ricerca dei moduli Python.

Quest'ultima impostazione permette a Python e Pytest di individuare correttamente il package `app`.

### 3.4 Installazione delle dipendenze

Il Dockerfile copia `requirements.txt` nell'immagine e installa le dipendenze tramite:

`pip install --no-cache-dir -r requirements.txt`

Successivamente copia nell'immagine:

- La cartella `app`, contenente il codice applicativo.
- La cartella `migrations`, contenente le revisioni Alembic.
- Il file `alembic.ini`, contenente la configurazione di Alembic.

I test automatici non vengono copiati nell'immagine.

### 3.5 Avvio dell'applicazione

Il comando predefinito del Dockerfile avvia Uvicorn:

`uvicorn app.main:app --host 0.0.0.0 --port 8000`

L'opzione `--host 0.0.0.0` permette al server di ricevere connessioni dall'esterno del container.

Il comando predefinito non utilizza `--reload`.

Durante lo sviluppo, il comando viene sostituito dalla configurazione presente in `docker-compose.override.yml`, che abilita il riavvio automatico.

## 4. Variabili d'ambiente

Le variabili d'ambiente sono definite nel file:

`backend/.env`

Il modello di configurazione è disponibile in:

`backend/.env.example`

Le variabili utilizzate sono:

| Variabile | Funzione |
|---|---|
| `MARIADB_ROOT_PASSWORD` | Password dell'utente amministratore MariaDB |
| `MARIADB_DATABASE` | Nome del database |
| `MARIADB_USER` | Nome dell'utente applicativo |
| `MARIADB_PASSWORD` | Password dell'utente applicativo |
| `JWT_SECRET` | Segreto utilizzato per la firma dei token JWT |

Docker Compose utilizza queste variabili per configurare il database e costruire la stringa di connessione del backend.

Il backend riceve inoltre:

| Variabile | Valore predefinito | Funzione |
|---|---|---|
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Durata degli access token |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `30` | Durata dei refresh token |

Il file `.env` non deve essere inserito nel repository Git perché contiene informazioni riservate.

Il file `.env.example` può essere versionato perché rappresenta un modello di configurazione. I valori di esempio presenti sono destinati esclusivamente allo sviluppo e non devono essere utilizzati in produzione.

Le credenziali devono essere robuste, univoche e conservate in modo sicuro.

La modifica delle password MariaDB nel file `.env` deve essere accompagnata dall'aggiornamento delle credenziali degli account corrispondenti direttamente nel database.

La modifica di `JWT_SECRET` invalida i token JWT firmati con il precedente segreto.

## 5. Connessione tra Backend e Database

Il backend utilizza la variabile `DATABASE_URL`, fornita attraverso la configurazione Docker Compose utilizzando le variabili definite nell'ambiente.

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

Il backend non deve utilizzare `localhost` per collegarsi a MariaDB, perché i due servizi si trovano in container distinti.

## 6. Persistenza dei dati

Il database utilizza un volume Docker dichiarato nella configurazione Compose con il nome logico:

`mariadb_data`

Il volume viene montato nella directory:

`/var/lib/mysql`

Questa configurazione permette di conservare i dati anche quando i container vengono arrestati, eliminati o ricreati.

Docker Compose può aggiungere automaticamente il nome del progetto al nome del volume. Ad esempio, con un progetto denominato `backend`, il volume effettivo può essere:

`backend_mariadb_data`

La persistenza del volume non sostituisce un sistema di backup: i dati devono essere comunque protetti attraverso procedure dedicate.

La ricostruzione dell'immagine del backend non modifica il volume del database.

L'arresto dei servizi o la ricreazione dei container non comporta la cancellazione dei dati persistenti, purché non venga richiesto esplicitamente di eliminare i volumi.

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

La cartella `tests/` viene esclusa dall'immagine perché i test sono disponibili tramite il volume aggiuntivo della configurazione di sviluppo.

L'esclusione dal contesto di build non impedisce il montaggio della cartella attraverso un volume Docker.

La cartella `migrations/` non deve essere esclusa dal contesto di build, perché viene copiata nell'immagine Docker ed è necessaria per l'esecuzione di Alembic.

L'esclusione di `.env` impedisce che le credenziali vengano inserite accidentalmente nell'immagine.

## 8. Comandi principali

I comandi Docker Compose devono essere eseguiti dalla cartella `backend`.

### 8.1 Ambiente di sviluppo

Avvio dei servizi con costruzione dell'immagine:

`sudo docker compose up --build -d`

Ricostruzione e ricreazione del backend:

`sudo docker compose up -d --build --force-recreate backend`

Visualizzazione dello stato:

`sudo docker compose ps`

Consultazione dei log:

`sudo docker compose logs`

Consultazione dei log del backend:

`sudo docker compose logs -f backend`

Arresto dei servizi:

`sudo docker compose down`

### 8.2 Test automatici

I test ordinari vengono eseguiti all'interno del container backend:

`sudo docker compose exec backend pytest -v`

La configurazione di sviluppo rende disponibile la cartella `tests/` all'interno del container.

Il percorso `/app` è già configurato tramite `PYTHONPATH`, quindi non è necessario specificarlo manualmente durante l'esecuzione di Pytest.

Gli script presenti in `integration_tests/` sono invece test autonomi e devono essere eseguiti separatamente, predisponendo il database `carbulog_test`.

### 8.3 Utilizzo della configurazione principale senza override

Per avviare i servizi utilizzando esclusivamente la configurazione principale, senza caricare automaticamente l'override di sviluppo, bisogna specificare esplicitamente il file Compose:

`sudo docker compose -f docker-compose.yml up -d --build`

In questo modo:

- Non vengono montati i volumi locali del codice.
- Non viene montata la cartella dei test.
- Uvicorn utilizza il comando predefinito del Dockerfile, senza `--reload`.
- Il backend utilizza il codice incluso nell'immagine Docker.

Anche gli altri comandi destinati alla gestione di questo ambiente devono utilizzare esplicitamente `-f docker-compose.yml`, per evitare di caricare l'override locale.

Questa modalità utilizza la configurazione principale, ma non costituisce da sola una configurazione di produzione completa.

### 8.4 Attenzione alla persistenza

Il comando:

`sudo docker compose down`

arresta e rimuove i container e la rete del progetto, ma non elimina il volume nominato `mariadb_data`.

**Attenzione:** il comando:

`sudo docker compose down -v`

elimina anche i volumi dichiarati nel progetto e può comportare la perdita dei dati del database.

Non utilizzare quest'ultimo comando su un ambiente contenente dati da conservare.

## 9. Sicurezza e produzione

La configurazione principale è predisposta per separare l'esecuzione dell'applicazione dall'ambiente di sviluppo.

Prima di un utilizzo effettivo in produzione sarà comunque necessario:

- Utilizzare password robuste e univoche.
- Non distribuire il file `.env`.
- Proteggere il segreto JWT.
- Rivedere l'esposizione delle porte sull'host.
- Configurare HTTPS e le opportune misure di sicurezza dell'API.
- Predisporre backup periodici del database.
- Definire una procedura di ripristino dei backup.
- Gestire in modo controllato le migrazioni Alembic.
- Valutare una configurazione dedicata per la gestione e la conservazione dei log.
- Verificare gli aggiornamenti delle immagini Docker e delle dipendenze.

La configurazione di produzione non deve utilizzare `--reload` né montare direttamente il codice sorgente dal computer host.

## 10. Aggiornamento del documento

Il documento deve essere aggiornato quando cambiano:

- La configurazione Docker.
- Le immagini utilizzate.
- I servizi e le relative dipendenze.
- I volumi e le porte.
- Le variabili d'ambiente.
- Le modalità di esecuzione in sviluppo e produzione.
- Le procedure di build, test e distribuzione.

**Stato del documento:** aggiornato al 31 dicembre 2026.