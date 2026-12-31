# CarbuLog – Backend

Backend di CarbuLog, sviluppato in Python con FastAPI.

Il servizio espone API REST per la gestione degli utenti, dei veicoli, delle condivisioni, dei rifornimenti, delle spese, delle manutenzioni e dei promemoria.

Il backend utilizza MariaDB come database relazionale, SQLAlchemy per la gestione dei dati e Docker Compose per l'ambiente di esecuzione.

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
| Pydantic | Validazione dei dati |
| pwdlib / Argon2 | Protezione delle password |
| JWT | Autenticazione |
| Pytest | Test automatici |
| HTTPX | Test delle API |
| Docker Compose | Gestione dell'ambiente di esecuzione |

## 2. Requisiti

Per utilizzare il backend in ambiente di sviluppo sono necessari:

- Docker Engine.
- Docker Compose v2.
- Git.
- Un terminale Linux o un ambiente compatibile con Docker.

Per eseguire i test e sviluppare direttamente nell'ambiente Python locale sono inoltre necessari:

- Python 3.13.
- `pip`.
- Un ambiente virtuale Python.

Non è necessario installare localmente MariaDB per eseguire il backend tramite Docker.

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

## 7. Funzionalità applicative

Il backend comprende i seguenti ambiti funzionali:

| Modulo | Funzionalità |
|---|---|
| Utenti | Gestione degli utenti e autenticazione |
| Veicoli | Creazione, consultazione, modifica ed eliminazione dei veicoli |
| Condivisioni | Inviti e gestione degli accessi condivisi |
| Rifornimenti | Registrazione e gestione dei rifornimenti e delle ricariche |
| Spese | Registrazione e gestione delle spese associate ai veicoli |
| Manutenzioni | Registrazione e gestione degli interventi di manutenzione |
| Promemoria | Gestione dei promemoria associati ai veicoli |

### 7.1 Gestione dei veicoli

Ogni veicolo deve avere:

- Nome personalizzato.
- Marca.
- Modello.
- Almeno un'alimentazione associata.

Altri dati identificativi e informativi possono essere facoltativi.

Il sistema supporta veicoli con diverse alimentazioni, comprese quelle elettriche.

### 7.2 Gestione delle condivisioni e dei permessi

Un veicolo può essere condiviso tra più utenti.

Sono previsti tre livelli di accesso:

| Ruolo | Permessi |
|---|---|
| Proprietario | Può consultare, creare, modificare ed eliminare tutti i record del veicolo |
| Collaboratore | Può consultare il veicolo, creare record e modificare o eliminare soltanto i propri |
| Lettore | Può soltanto consultare i dati del veicolo |

Le condivisioni prevedono la gestione degli inviti e dei relativi stati, tra cui:

- `IN_ATTESA`
- `ATTIVA`
- `REVOCATA`

Le operazioni di scrittura verificano i permessi prima di applicare le modifiche ai dati.

### 7.3 Gestione dei rifornimenti

Il modulo rifornimenti consente di registrare:

- Data e ora.
- Alimentazione utilizzata.
- Importo totale.
- Quantità e unità di misura, quando previste.
- Prezzo unitario.
- Chilometraggio.
- Chilometraggio dell'ultimo rifornimento, quando disponibile.
- Completamento del rifornimento.
- Metodo di pagamento.
- Distributore e informazioni aggiuntive.
- Dati relativi alla ricarica elettrica, quando applicabili.
- Note.

Il servizio verifica la coerenza del chilometraggio rispetto ai rifornimenti precedenti e successivi.

Sono inoltre previste operazioni di trasferimento di un rifornimento tra veicoli, con verifica dei permessi e dell'alimentazione associata al veicolo di destinazione.

### 7.4 Gestione delle spese

Il modulo spese consente di registrare e gestire le spese associate ai veicoli, con una categoria e le relative informazioni economiche.

Le operazioni rispettano le autorizzazioni previste per proprietari e collaboratori.

### 7.5 Gestione delle manutenzioni

Il modulo manutenzioni permette di registrare e gestire gli interventi effettuati sui veicoli.

Le operazioni rispettano le autorizzazioni previste per i diversi ruoli.

### 7.6 Gestione dei promemoria

Il modulo promemoria consente di gestire le scadenze associate ai veicoli.

Anche queste operazioni sono soggette ai controlli di accesso e ai permessi di scrittura.

## 8. Gestione delle transazioni e della concorrenza

I servizi applicativi gestiscono le transazioni attraverso SQLAlchemy.

Le operazioni di scrittura utilizzano:

- `commit()` per confermare le modifiche.
- `rollback()` per annullare le modifiche in caso di errore.
- `flush()` nei repository per inviare le modifiche al database senza confermare autonomamente la transazione.

Per coordinare le operazioni concorrenti vengono utilizzati lock pessimisti attraverso `SELECT ... FOR UPDATE`.

### 8.1 Ordine di acquisizione dei lock

Per le operazioni sui record viene utilizzato il seguente protocollo, quando applicabile:

1. Acquisizione del lock sul veicolo.
2. Verifica corrente della condivisione e dei permessi.
3. Acquisizione del lock sul record interessato, quando necessario.
4. Esecuzione delle modifiche e conferma della transazione.

Quando un'operazione coinvolge più veicoli, i relativi lock vengono acquisiti in ordine crescente di identificativo.

Questo criterio riduce il rischio di deadlock dovuti all'acquisizione dei lock in ordine differente.

### 8.2 Letture correnti e identity map

Le operazioni che richiedono una lettura aggiornata dei dati utilizzano, quando necessario:

- `with_for_update()` per acquisire un lock pessimista e ottenere una lettura corrente su MariaDB/InnoDB.
- `populate_existing=True` per aggiornare gli oggetti già presenti nella identity map di SQLAlchemy.

Le normali query di consultazione non acquisiscono automaticamente lock.

**Nota:** il comportamento effettivo dei lock dipende dal database e dal relativo livello di isolamento. I test SQLite non costituiscono una verifica del comportamento di `SELECT FOR UPDATE` su MariaDB/InnoDB.

## 9. Test automatici

Il progetto dispone di due categorie di test:

- Test automatici ordinari.
- Test di integrazione dedicati alla concorrenza.

### 9.1 Test ordinari

La directory `tests/` contiene i test dei repository, dei servizi, delle API, delle validazioni e dei permessi.

I test ordinari utilizzano SQLite per isolare le operazioni e verificare il comportamento dei componenti applicativi.

Per eseguire la suite completa nell'ambiente Python locale:

```bash
pytest -q
```

Per eseguire i test all'interno del container:

```bash
sudo docker compose exec backend pytest -q
```

Per eseguire i test di un singolo modulo:

```bash
pytest -q tests/test_rifornimento_service.py
```

### 9.2 Test di integrazione e concorrenza

La directory `integration_tests/` contiene script Python autonomi dedicati alla verifica delle operazioni concorrenti sui rifornimenti.

Sono presenti i seguenti scenari:

| File | Scenario |
|---|---|
| `test_rifornimento_concurrency.py` | Concorrenza tra inserimenti di rifornimenti sullo stesso veicolo |
| `test_rifornimento_update_concurrency.py` | Concorrenza durante la modifica dei rifornimenti |
| `test_rifornimento_transfer_concurrency.py` | Concorrenza durante il trasferimento dei rifornimenti |
| `test_rifornimento_transfer_update_concurrency.py` | Concorrenza tra trasferimenti e aggiornamenti |
| `test_rifornimento_transfer_insert_concurrency.py` | Concorrenza tra trasferimenti e nuovi inserimenti |

Questi script:

- Utilizzano sessioni SQLAlchemy separate.
- Simulano operazioni concorrenti attraverso thread.
- Utilizzano eventi di sincronizzazione per controllare l'ordine delle operazioni.
- Si collegano al database configurato attraverso `settings.DATABASE_URL`.
- Selezionano il database `carbulog_test` per isolare i dati di prova.
- Creano e rimuovono i propri dati di test.

Gli script non fanno parte della normale suite Pytest e devono essere eseguiti separatamente.

### 9.3 Esecuzione dei test di integrazione

Prima dell'esecuzione è necessario:

1. Configurare il database di test `carbulog_test`.
2. Verificare che l'utente MariaDB configurato abbia i permessi necessari.
3. Applicare le migrazioni al database di test.
4. Verificare che il backend e il database siano raggiungibili dall'ambiente Python utilizzato per eseguire gli script.

Gli script devono essere avviati singolarmente dalla directory principale del backend.

Esempio:

```bash
python integration_tests/test_rifornimento_concurrency.py
```

Per gli altri scenari utilizzare il rispettivo nome del file.

**Attenzione:** gli script eliminano i dati di prova creati durante l'esecuzione. Il database `carbulog_test` deve essere dedicato esclusivamente ai test e non deve contenere dati applicativi da conservare.

La presenza degli script non implica che tutti gli scenari siano già stati verificati con successo su MariaDB/InnoDB.

### 9.4 Stato attuale dei test ordinari

Ultima esecuzione della suite completa:

| Risultato | Quantità |
|---|---:|
| Test superati | 460 |
| Test falliti | 0 |
| Warning | 1 |

È presente un warning di deprecazione relativo all'utilizzo di HTTPX con `starlette.testclient`. Non impedisce l'esecuzione dei test.

Il superamento della suite SQLite non costituisce una verifica completa del comportamento concorrente di MariaDB.

## 10. Struttura del backend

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
├── tests/                   # Test automatici ordinari
├── integration_tests/       # Test d'integrazione e concorrenza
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

## 11. Documentazione tecnica

La documentazione dettagliata è disponibile in `docs/`.

| Documento | Contenuto |
|---|---|
| `architecture/backend.md` | Architettura generale |
| `architecture/docker.md` | Configurazione Docker |
| `database/data-model.md` | Modello dei dati |
| `database/sqlalchemy.md` | Configurazione SQLAlchemy |
| `api/endpoints.md` | Endpoint REST |

## 12. Sicurezza e manutenzione

Alcune regole da rispettare durante lo sviluppo:

- Non versionare file `.env` o altre credenziali.
- Non memorizzare password in chiaro.
- Utilizzare le migrazioni Alembic per modificare lo schema del database.
- Aggiornare i test quando vengono introdotte nuove funzionalità.
- Aggiornare la documentazione quando cambiano architettura, API o configurazione.
- Verificare la suite di test prima di integrare modifiche importanti.
- Eseguire separatamente i test d'integrazione quando si modificano i meccanismi di concorrenza.
- Non eliminare il volume MariaDB durante le normali operazioni di aggiornamento.

## 13. Stato dello sviluppo

Il backend è in fase di sviluppo attivo.

Sono già presenti:

- Struttura applicativa basata su FastAPI.
- Modelli SQLAlchemy e schemi Pydantic.
- Repository e servizi applicativi.
- API REST per i principali ambiti funzionali.
- Sistema di autenticazione.
- Gestione dei veicoli e delle relative alimentazioni.
- Gestione delle condivisioni e dei permessi.
- Gestione di rifornimenti, spese, manutenzioni e promemoria.
- Gestione delle transazioni e misure di coordinamento della concorrenza.
- Migrazioni tramite Alembic.
- Suite di test automatici con 460 test superati nell'ultima esecuzione.
- Cinque script dedicati ai test d'integrazione e alla concorrenza dei rifornimenti.

Restano da completare e verificare:

- Esecuzione e validazione degli scenari d'integrazione su MariaDB/InnoDB.
- Verifica complessiva del comportamento concorrente dei servizi.
- Revisione complessiva della sicurezza e delle API.
- Completamento della documentazione tecnica.
- Integrazione con l'applicazione Android.

---

**Progetto:** CarbuLog  
**Componente:** Backend  
**Linguaggio:** Python 3.13  
**Framework:** FastAPI  
**Database:** MariaDB 11.4