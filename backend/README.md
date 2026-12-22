# CarbuLog – Backend

Backend di CarbuLog, sviluppato in Python con FastAPI.

Il servizio espone API REST per la gestione degli utenti, dei veicoli, dei rifornimenti, delle spese, delle manutenzioni e dei promemoria.

Il backend utilizza MariaDB come database relazionale e Docker Compose per gestire l'ambiente di esecuzione.

## 1. Tecnologie

| Tecnologia | Versione / Utilizzo |
|---|---|
| Python | 3.13 |
| FastAPI | Framework API REST |
| Uvicorn | Server ASGI |
| SQLAlchemy | 2.x |
| PyMySQL | Driver MariaDB |
| MariaDB | 11.4 |
| Alembic | Migrazioni database |
| Pydantic | Validazione dati |
| pwdlib / Argon2 | Protezione password |
| JWT | Autenticazione |
| Pytest | Test automatici |
| HTTPX | Test delle API |
| Docker Compose | Ambiente di esecuzione |

## 2. Requisiti

Per utilizzare il backend in ambiente di sviluppo sono necessari:

- Docker Engine.
- Docker Compose v2.
- Git.
- Un terminale Linux o un ambiente compatibile con Docker.

Non è necessario installare localmente Python o MariaDB per eseguire il backend tramite Docker.

## 3. Configurazione dell'ambiente

Clonare il repository e accedere alla cartella del backend:

```bash
git clone <URL_DEL_REPOSITORY>
cd CarbuLog/backend
```

Creare il file `.env` partendo dal modello:

```bash
cp .env.example .env
```

Il file `.env` contiene le variabili necessarie alla configurazione dei servizi.

Le variabili previste sono:

| Variabile | Descrizione |
|---|---|
| `MARIADB_ROOT_PASSWORD` | Password dell'utente amministratore MariaDB |
| `MARIADB_DATABASE` | Nome del database applicativo |
| `MARIADB_USER` | Utente MariaDB utilizzato dal backend |
| `MARIADB_PASSWORD` | Password dell'utente MariaDB applicativo |
| `JWT_SECRET` | Segreto utilizzato per firmare i token JWT |

Generare un segreto JWT casuale:

```bash
openssl rand -hex 32
```

Inserire il risultato nella variabile `JWT_SECRET` del file `.env`.

Le credenziali contenute nel file `.env.example` sono esclusivamente dimostrative e devono essere sostituite con valori adeguati.

**Non pubblicare mai il file `.env` e non inserire credenziali reali nei commit Git.**

## 4. Avvio con Docker Compose

La configurazione Docker è suddivisa tra:

- `docker-compose.yml`: configurazione principale dei servizi.
- `docker-compose.override.yml`: configurazione aggiuntiva per lo sviluppo locale.

Docker Compose carica automaticamente il file override quando entrambi sono presenti nella directory.

Per costruire le immagini e avviare i servizi:

```bash
sudo docker compose up --build -d
```

I servizi avviati sono:

| Container | Servizio | Porta |
|---|---|---|
| `carbulog-backend` | FastAPI / Uvicorn | 8000 |
| `carbulog-database` | MariaDB | Rete interna Docker |

Durante lo sviluppo, il codice applicativo viene montato nel container e Uvicorn utilizza `--reload` per rilevare automaticamente le modifiche.

### Verifica dello stato

```bash
sudo docker compose ps
```

Per visualizzare i log del backend:

```bash
sudo docker compose logs -f backend
```

Per visualizzare i log del database:

```bash
sudo docker compose logs -f database
```

Per arrestare i servizi:

```bash
sudo docker compose down
```

Il comando precedente arresta e rimuove i container, ma mantiene il volume del database.

**Non utilizzare `docker compose down -v` senza una precisa necessità:** l'opzione `-v` elimina anche i volumi e può comportare la perdita dei dati persistenti.

## 5. Verifica delle API

Con il backend avviato, gli endpoint di controllo sono disponibili agli indirizzi:

- `http://localhost:8000/health`
- `http://localhost:8000/health/database`

La documentazione interattiva generata da FastAPI è disponibile su:

- `http://localhost:8000/docs`
- `http://localhost:8000/redoc`

L'endpoint `/health/database` verifica la comunicazione con MariaDB attraverso una query `SELECT 1`.

## 6. Migrazioni del database

Le migrazioni vengono gestite tramite Alembic.

Per visualizzare la revisione attualmente applicata:

```bash
sudo docker compose exec backend alembic current
```

Per visualizzare la cronologia delle migrazioni:

```bash
sudo docker compose exec backend alembic history
```

Per applicare tutte le migrazioni disponibili:

```bash
sudo docker compose exec backend alembic upgrade head
```

Per verificare che i modelli SQLAlchemy siano coerenti con lo schema del database:

```bash
sudo docker compose exec backend alembic check
```

Le migrazioni sono conservate in:

`migrations/versions/`

Le modifiche allo schema devono essere gestite attraverso nuove migrazioni, evitando modifiche manuali non documentate al database.

## 7. Test automatici

I test automatici vengono eseguiti tramite Pytest.

Per avviare la suite completa:

```bash
sudo docker compose exec backend pytest -v
```

I test principali utilizzano SQLite per isolare le operazioni e verificare il comportamento dei componenti applicativi.

Gli script di integrazione dedicati, presenti in `integration_tests/`, permettono invece di verificare specifici scenari utilizzando MariaDB, compresi alcuni casi di concorrenza.

Questi script sono separati dalla normale esecuzione della suite Pytest.

## 8. Struttura del backend

```text
backend/
├── app/
│   ├── api/                 # Router ed endpoint REST
│   ├── core/                # Configurazione e sicurezza
│   ├── database/            # Connessione e sessioni SQLAlchemy
│   ├── models/              # Modelli ORM
│   ├── repositories/        # Accesso ai dati
│   ├── schemas/             # Schemi Pydantic
│   ├── services/            # Logica applicativa
│   └── main.py              # Applicazione FastAPI
│
├── migrations/
│   ├── versions/            # Revisioni Alembic
│   └── env.py
│
├── tests/                   # Test automatici
├── integration_tests/       # Test di integrazione
├── docs/                    # Documentazione tecnica
│
├── .env                     # Configurazione locale
├── .env.example             # Modello configurazione
├── .dockerignore
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── docker-compose.override.yml
├── alembic.ini
└── requirements.txt
```

## 9. Documentazione tecnica

La documentazione dettagliata è disponibile in `docs/`.

| Documento | Contenuto |
|---|---|
| `architecture/backend.md` | Architettura generale |
| `architecture/docker.md` | Configurazione Docker |
| `database/data-model.md` | Modello dei dati |
| `database/sqlalchemy.md` | Configurazione SQLAlchemy |
| `api/endpoints.md` | Endpoint REST |

## 10. Sicurezza e manutenzione

Alcune regole da rispettare durante lo sviluppo:

- Non versionare file `.env` o altre credenziali.
- Non memorizzare password in chiaro.
- Utilizzare le migrazioni Alembic per modificare lo schema del database.
- Aggiornare i test quando vengono introdotte nuove funzionalità.
- Aggiornare la documentazione quando cambiano architettura, API o configurazione.
- Verificare la suite di test prima di integrare modifiche importanti.
- Non eliminare il volume MariaDB durante le normali operazioni di aggiornamento.

## 11. Stato dello sviluppo

Il backend è in fase di sviluppo attivo.

La struttura architetturale, il sistema di autenticazione, i principali modelli applicativi, i servizi, le API e i test sono già presenti.

Le funzionalità vengono ampliate progressivamente e integrate con il client Android.

---

**Progetto:** CarbuLog  
**Componente:** Backend  
**Linguaggio:** Python 3.13  
**Framework:** FastAPI