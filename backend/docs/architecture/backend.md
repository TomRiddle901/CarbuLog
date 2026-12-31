# Architettura del Backend – CarbuLog

## 1. Introduzione

Il backend di CarbuLog è il componente responsabile della gestione dei dati e della logica applicativa lato server.

Espone un'API REST attraverso la quale l'applicazione Android comunica con il server. Gestisce l'autenticazione degli utenti, l'autorizzazione alle operazioni, l'accesso al database e i servizi necessari al funzionamento dell'applicazione.

L'architettura è progettata per essere modulare, manutenibile e predisposta a successive estensioni.

Il backend utilizza un'organizzazione a livelli, separando la gestione delle richieste HTTP, la logica applicativa e l'accesso ai dati.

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
- **Integration Tests:** contiene gli script dedicati alla verifica di scenari d'integrazione e concorrenza.

La separazione delle responsabilità permette di mantenere il codice organizzato e facilita la manutenzione e l'estensione del progetto.

### 3.1 Struttura dei livelli applicativi

Il backend segue un'organizzazione a livelli.

**API – Presentation Layer**

Riceve le richieste HTTP, gestisce i parametri, utilizza le dipendenze FastAPI e restituisce le risposte al client.

**Services – Business Logic Layer**

Contiene le regole applicative, verifica i permessi, coordina le operazioni e gestisce le transazioni.

**Repositories – Data Access Layer**

Incapsula le interrogazioni e le operazioni di persistenza attraverso SQLAlchemy.

**Models – Data Model Layer**

Definisce le entità ORM e le relazioni che rappresentano la struttura dei dati nel database.

Gli schemi Pydantic vengono utilizzati per separare la rappresentazione dei dati ricevuti e restituiti dalle entità persistenti.

## 4. Comunicazione tra i componenti

L'applicazione Android comunica con il backend tramite API REST.

Il backend utilizza SQLAlchemy per accedere a MariaDB attraverso il driver PyMySQL.

Il flusso generale di una richiesta è il seguente:

1. L'applicazione Android invia una richiesta HTTP.
2. FastAPI riceve la richiesta e la inoltra all'endpoint corrispondente.
3. Gli schemi Pydantic verificano la struttura e la validità dei dati ricevuti.
4. Le dipendenze dell'API verificano, quando necessario, l'identità dell'utente.
5. Il service esegue la logica applicativa e applica le regole del dominio.
6. Il service utilizza i repository per accedere ai dati.
7. I repository eseguono le operazioni tramite SQLAlchemy.
8. SQLAlchemy comunica con MariaDB attraverso PyMySQL.
9. Il backend restituisce una risposta HTTP al client.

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

I dati vengono conservati in un volume Docker persistente, in modo da mantenerli anche quando i container vengono arrestati o ricreati.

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

### 6.1 Gestione delle sessioni e delle transazioni

Le operazioni sul database vengono eseguite attraverso sessioni SQLAlchemy.

La gestione delle transazioni è responsabilità dei servizi applicativi.

I repository eseguono le operazioni di accesso ai dati e utilizzano `flush()` quando necessario, senza confermare autonomamente la transazione.

I servizi gestiscono invece:

- `commit()`: conferma le modifiche effettuate.
- `rollback()`: annulla le modifiche in caso di errore.
- `refresh()`: aggiorna gli oggetti ORM dopo le operazioni di persistenza, quando necessario.

Questa separazione permette di coordinare più operazioni appartenenti alla stessa transazione.

### 6.2 Migrazioni del database

Le modifiche allo schema del database vengono gestite tramite Alembic.

Le migrazioni permettono di mantenere allineata la struttura del database con i modelli SQLAlchemy, evitando modifiche manuali non documentate alle tabelle.

## 7. API e funzionalità implementate

Il backend dispone di endpoint REST per la gestione delle funzionalità applicative.

Tra le principali funzionalità implementate rientrano:

- Registrazione, autenticazione e gestione delle sessioni utente.
- Generazione e verifica dei token JWT.
- Gestione dei veicoli.
- Gestione delle alimentazioni associate ai veicoli.
- Gestione delle condivisioni e dei relativi permessi.
- Registrazione e gestione dei rifornimenti e delle ricariche elettriche.
- Gestione delle spese.
- Gestione degli interventi di manutenzione.
- Gestione dei promemoria.
- Verifica dello stato del backend e della connessione al database.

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

Le operazioni di scrittura verificano lo stato della condivisione e il ruolo dell'utente prima di applicare le modifiche.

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

### 7.7 Endpoint di controllo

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

Le operazioni di scrittura distinguono inoltre tra il proprietario del veicolo e gli utenti collaboratori, verificando l'autore del record quando necessario.

### 8.4 Gestione delle credenziali

Le informazioni sensibili, come le password del database e il segreto utilizzato per firmare i token JWT, vengono gestite tramite variabili d'ambiente.

Il file `.env` contiene i valori utilizzati nell'ambiente locale e non deve essere pubblicato nel repository Git.

Il segreto JWT e le credenziali del database devono essere mantenuti riservati e adeguatamente protetti.

## 9. Gestione della concorrenza

La gestione della concorrenza è particolarmente importante per CarbuLog, perché più utenti possono accedere contemporaneamente allo stesso veicolo e modificare i relativi dati.

Per coordinare le operazioni concorrenti il backend utilizza transazioni SQLAlchemy e lock pessimisti attraverso `SELECT ... FOR UPDATE`.

### 9.1 Lock sui veicoli

Il veicolo viene utilizzato come punto di sincronizzazione per le operazioni che modificano i suoi dati.

Le operazioni di scrittura acquisiscono il lock sul veicolo prima di procedere con le verifiche dei permessi e con le modifiche ai record associati.

In questo modo, le operazioni concorrenti che rispettano lo stesso protocollo vengono coordinate attraverso il lock del veicolo.

### 9.2 Lock sulle condivisioni

Anche le operazioni che modificano lo stato di una condivisione devono coordinarsi con le operazioni di scrittura sui veicoli.

Per questo motivo, il protocollo prevede:

1. Una lettura iniziale della condivisione per individuare il veicolo interessato.
2. L'acquisizione del lock sul veicolo.
3. Una nuova lettura bloccante della condivisione.
4. La verifica aggiornata dello stato, del destinatario e dei permessi.
5. L'esecuzione dell'operazione.

Questo permette di coordinare le modifiche ai permessi con le operazioni che utilizzano gli stessi permessi.

### 9.3 Ordine di acquisizione dei lock

Per ridurre il rischio di deadlock viene mantenuto un ordine coerente di acquisizione dei lock.

Per le operazioni che coinvolgono un solo veicolo:

1. Veicolo.
2. Condivisione, quando necessaria.
3. Record interessato, quando necessario.

Per le operazioni che coinvolgono più veicoli, come il trasferimento di un rifornimento, i lock dei veicoli vengono acquisiti in ordine crescente di identificativo.

Successivamente vengono acquisiti gli eventuali lock aggiuntivi necessari.

### 9.4 Letture correnti e identity map

Le normali query di consultazione non acquisiscono automaticamente lock.

Quando un'operazione richiede una lettura aggiornata dei dati vengono utilizzate, quando necessario, le opzioni SQLAlchemy:

- `with_for_update()`: richiede un lock pessimista sulla riga selezionata.
- `populate_existing=True`: forza l'aggiornamento degli oggetti già presenti nella identity map della sessione.

Queste opzioni sono particolarmente importanti quando una sessione ha già caricato un oggetto e deve verificare nuovamente il suo stato dopo un'attesa dovuta a un'altra transazione.

Il comportamento effettivo dipende dal database e dal relativo livello di isolamento. In particolare, SQLite non riproduce il comportamento dei lock InnoDB di MariaDB.

## 10. Migrazioni e test

### 10.1 Migrazioni del database

Il progetto utilizza Alembic per gestire l'evoluzione dello schema del database.

Le migrazioni si trovano nella cartella:

`migrations/versions/`

Ogni migrazione descrive le modifiche da applicare allo schema e, quando previsto, le relative operazioni di downgrade.

La versione dello schema applicata viene registrata nella tabella `alembic_version`.

### 10.2 Test automatici ordinari

Il backend utilizza Pytest per verificare il corretto funzionamento delle funzionalità implementate.

La directory `tests/` contiene test relativi a:

- Servizi applicativi.
- Repository.
- Endpoint REST.
- Autenticazione e autorizzazione.
- Validazione dei dati.
- Regole di coerenza dei rifornimenti.
- Gestione degli errori e dei casi limite.

I test ordinari utilizzano SQLite per isolare le operazioni e verificare il comportamento dei componenti applicativi.

L'ultima esecuzione documentata della suite completa ha prodotto:

| Risultato | Quantità |
|---|---:|
| Test superati | 460 |
| Test falliti | 0 |
| Warning | 1 |

Il warning riguarda una deprecazione relativa all'utilizzo di HTTPX con `starlette.testclient` e non ha impedito il superamento dei test.

Il superamento della suite SQLite non costituisce una verifica del comportamento dei lock di MariaDB/InnoDB.

### 10.3 Test d'integrazione e concorrenza

La directory `integration_tests/` contiene cinque script Python autonomi dedicati alla verifica di scenari concorrenti relativi ai rifornimenti.

| File | Scenario |
|---|---|
| `test_rifornimento_concurrency.py` | Concorrenza tra inserimenti di rifornimenti sullo stesso veicolo |
| `test_rifornimento_update_concurrency.py` | Concorrenza durante la modifica dei rifornimenti |
| `test_rifornimento_transfer_concurrency.py` | Concorrenza durante il trasferimento dei rifornimenti |
| `test_rifornimento_transfer_update_concurrency.py` | Concorrenza tra trasferimenti e aggiornamenti |
| `test_rifornimento_transfer_insert_concurrency.py` | Concorrenza tra trasferimenti e nuovi inserimenti |

Questi script sono separati dalla normale suite Pytest e utilizzano sessioni SQLAlchemy distinte per simulare operazioni concorrenti.

Lo script `test_rifornimento_concurrency.py`, ad esempio:

- Crea dati di prova isolati.
- Avvia due thread con sessioni database separate.
- Utilizza eventi di sincronizzazione per controllare l'ordine delle operazioni.
- Verifica che una seconda operazione attenda il rilascio del lock detenuto dalla prima.
- Controlla che il secondo inserimento venga rifiutato quando il chilometraggio non rispetta la sequenza dei rifornimenti.
- Verifica i dati persistiti nel database.
- Elimina i dati creati durante il test.

Gli script utilizzano `settings.DATABASE_URL` come base per la connessione e selezionano il database `carbulog_test`.

Il database di test deve essere dedicato esclusivamente a queste verifiche e deve essere predisposto prima dell'esecuzione.

La presenza di questi script non dimostra, da sola, che tutti gli scenari siano stati eseguiti con successo su MariaDB/InnoDB. La loro esecuzione e validazione costituisce una verifica distinta rispetto alla suite ordinaria.

## 11. Documentazione tecnica

La documentazione dettagliata è disponibile nella directory `docs/`.

| Documento | Contenuto |
|---|---|
| `architecture/backend.md` | Architettura generale del backend |
| `architecture/docker.md` | Configurazione Docker e ambiente di esecuzione |
| `database/data-model.md` | Modello dei dati e relazioni |
| `database/sqlalchemy.md` | Configurazione e utilizzo di SQLAlchemy |
| `api/endpoints.md` | Documentazione degli endpoint REST |

La documentazione deve essere mantenuta aggiornata insieme al codice sorgente.

## 12. Funzionalità e sviluppi futuri

L'architettura attuale costituisce la base del backend di CarbuLog.

Le successive fasi di sviluppo comprendono:

- Completamento e ampliamento degli endpoint applicativi.
- Integrazione completa con l'applicazione Android.
- Implementazione delle funzionalità di sincronizzazione tra dispositivo e server.
- Ampliamento delle statistiche e dei sistemi di analisi.
- Miglioramento del sistema di distribuzione e aggiornamento del backend.
- Ampliamento dei test automatici e di integrazione.
- Verifiche aggiuntive di sicurezza e ottimizzazione delle prestazioni.
- Validazione dei meccanismi di concorrenza direttamente su MariaDB/InnoDB.

## 13. Aggiornamento del documento

Questo documento deve essere aggiornato quando vengono introdotte modifiche significative all'architettura del backend, alle tecnologie utilizzate, alla struttura dei componenti o alle modalità di comunicazione tra i servizi.

**Stato del documento:** aggiornato al 31 dicembre 2026