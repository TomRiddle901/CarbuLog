# Documentazione API REST – CarbuLog

## 1. Introduzione

Il backend di CarbuLog espone un'API REST realizzata con FastAPI.

L'API consente ai client, tra cui l'applicazione Android, di comunicare con il server attraverso richieste HTTP.

Gli endpoint restituiscono risposte in formato JSON, salvo quelli che non prevedono un corpo nella risposta.

La validazione dei dati in ingresso e in uscita viene gestita attraverso schemi Pydantic. Le regole applicative e i controlli di autorizzazione vengono invece implementati nel livello service e nelle dipendenze del backend.

L'autenticazione degli utenti utilizza access token JWT e refresh token. Gli endpoint che richiedono un utente autenticato utilizzano lo schema HTTP Bearer.

## 2. Informazioni generali

| Proprietà | Valore |
|---|---|
| Nome API | CarbuLog API |
| Versione | 1.0.0 |
| Framework | FastAPI |
| Protocollo | HTTP (ambiente di sviluppo) |
| Formato delle risposte | JSON |
| Porta di sviluppo | 8000 |
| Documentazione interattiva | `/docs` |
| Documentazione alternativa | `/redoc` |
| Specifica OpenAPI | `/openapi.json` |

URL base dell'ambiente locale:

`http://127.0.0.1:8000`

In ambiente di produzione l'API dovrà essere esposta attraverso HTTPS.

## 3. Autenticazione

L'autenticazione permette di identificare gli utenti e proteggere gli endpoint che richiedono l'accesso a dati personali o condivisi.

Il sistema utilizza due tipologie di token:

- **Access token:** JWT firmato dal backend, utilizzato per autenticare le richieste.
- **Refresh token:** token opaco utilizzato per ottenere un nuovo access token senza effettuare nuovamente il login.

### 3.1 Access token

L'access token viene generato dopo una registrazione con accesso automatico oppure dopo un login.

Caratteristiche:

| Proprietà | Valore |
|---|---|
| Formato | JWT |
| Algoritmo di firma | HS256 |
| Durata predefinita | 15 minuti |
| Utilizzo | Autenticazione delle richieste |
| Identificativo utente | Claim `sub` |
| Tipo di token | `access` |

Il payload del token contiene:

- `sub`: identificativo dell'utente, rappresentato come stringa.
- `iat`: data e ora di emissione.
- `exp`: data e ora di scadenza.
- `type`: tipologia del token, impostata a `access`.

Il token viene firmato utilizzando il segreto configurato sul backend. Il segreto non deve essere comunicato al client.

### 3.2 Refresh token

Il refresh token viene generato dal backend e restituito al client insieme all'access token.

Caratteristiche:

| Proprietà | Valore |
|---|---|
| Formato | Token opaco casuale |
| Generazione | `secrets.token_urlsafe(64)` |
| Memorizzazione nel database | Hash SHA-256 |
| Durata predefinita | 30 giorni |
| Utilizzo | Rinnovo della sessione |

Il refresh token originale non viene memorizzato in chiaro nel database. Viene salvato esclusivamente il suo hash SHA-256.

Ogni rinnovo comporta la rotazione del refresh token:

1. Il client invia il refresh token attualmente in uso.
2. Il backend calcola il relativo hash.
3. Il backend individua la sessione corrispondente.
4. Vengono controllate la validità, la scadenza e l'eventuale revoca.
5. Viene generato un nuovo refresh token.
6. Il vecchio hash viene sostituito con quello del nuovo token.
7. Il backend restituisce una nuova coppia di token.

Il refresh token precedente non è più utilizzabile dopo il rinnovo.

### 3.3 Invio dell'access token

Gli endpoint protetti richiedono il token nell'header HTTP `Authorization`.

Formato:

```http
Authorization: Bearer <access_token>
```

Il backend verifica:

- La presenza delle credenziali.
- La validità della firma JWT.
- La scadenza del token.
- La presenza del claim `sub`.
- La correttezza del claim `type`.
- L'esistenza dell'utente associato al token.

Se l'autenticazione non è valida, viene restituito HTTP `401 Unauthorized`.

### 3.4 Gestione delle sessioni

Le sessioni sono memorizzate nella tabella `sessione`.

Ogni sessione contiene:

| Campo | Descrizione |
|---|---|
| `id_sessione` | Identificativo della sessione |
| `utente_id` | Utente associato alla sessione |
| `refresh_token_hash` | Hash SHA-256 del refresh token |
| `data_creazione` | Data di creazione |
| `data_scadenza` | Data di scadenza |
| `ultimo_utilizzo` | Data dell'ultimo rinnovo |
| `data_revoca` | Data di eventuale revoca |

Il logout revoca la sessione associata al refresh token.

La verifica degli access token attualmente controlla la validità del JWT e l'esistenza dell'utente. La revoca della sessione viene applicata al refresh token; un access token già emesso può quindi rimanere utilizzabile fino alla propria scadenza.

## 4. Endpoint disponibili

Gli endpoint attualmente implementati sono suddivisi nelle seguenti categorie:

- Health: verifica dello stato dell'API e della connessione al database.
- Authentication: registrazione, login, rinnovo dei token, logout e profilo utente.
- Rifornimenti: consultazione, creazione, modifica ed eliminazione dei rifornimenti e delle ricariche.

### 4.1 Health – Verifica dello stato dell'API

**Metodo:** GET

**Percorso:** `/health`

**Autenticazione:** Non richiesta.

**Descrizione:**

Verifica che il backend FastAPI sia operativo e in grado di rispondere alle richieste HTTP.

**Richiesta:**

```http
GET /health HTTP/1.1
Host: 127.0.0.1:8000
```

**Risposta positiva:**

Codice HTTP: `200 OK`

```json
{
    "status": "ok",
    "application": "CarbuLog API"
}
```

**Significato dei campi:**

| Campo | Descrizione |
|---|---|
| `status` | Stato dell'API |
| `application` | Nome dell'applicazione |

Questo endpoint verifica esclusivamente la disponibilità dell'API. Non verifica la connessione al database.

### 4.2 Health – Verifica della connessione al database

**Metodo:** GET

**Percorso:** `/health/database`

**Autenticazione:** Non richiesta.

**Descrizione:**

Verifica che il backend riesca a comunicare con MariaDB attraverso SQLAlchemy.

L'endpoint riceve una sessione tramite la dipendenza `get_db()` ed esegue la query SQL:

```sql
SELECT 1;
```

**Richiesta:**

```http
GET /health/database HTTP/1.1
Host: 127.0.0.1:8000
```

**Risposta positiva:**

Codice HTTP: `200 OK`

```json
{
    "status": "ok",
    "database": "connected",
    "test_query": 1
}
```

**Significato dei campi:**

| Campo | Descrizione |
|---|---|
| `status` | Stato della verifica |
| `database` | Stato della connessione al database |
| `test_query` | Risultato della query SQL |

**Possibile risposta negativa:**

Codice HTTP: `503 Service Unavailable`

```json
{
    "detail": "Database connection failed"
}
```

Questa risposta viene restituita quando si verifica un errore durante l'accesso al database.

### 4.3 Authentication – Registrazione di un utente

**Metodo:** POST

**Percorso:** `/api/auth/register`

**Autenticazione:** Non richiesta.

**Descrizione:**

Permette di creare un nuovo account CarbuLog.

Il client invia nome, indirizzo email e password. Il backend valida i dati, genera l'hash della password tramite Argon2 e crea il nuovo utente.

**Richiesta:**

```http
POST /api/auth/register HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
```

```json
{
    "nome": "Mario Rossi",
    "email": "mario@example.com",
    "password": "Password123"
}
```

**Schema utilizzato:** `UtenteCreate`.

**Risposta positiva:**

Codice HTTP: `201 Created`

La risposta contiene i dati dell'utente secondo lo schema `UtenteResponse`.

```json
{
    "id_utente": 1,
    "nome": "Mario Rossi",
    "email": "mario@example.com",
    "data_creazione": "2026-12-19T10:00:00"
}
```

**Possibili errori:**

| Codice | Significato | Condizione |
|---|---|---|
| `409 Conflict` | Conflitto | Indirizzo email già registrato |
| `422 Unprocessable Entity` | Dati non validi | Errore di validazione dei campi |

La password non viene mai restituita nella risposta e non viene memorizzata in chiaro.

La registrazione non restituisce automaticamente una coppia di token: per autenticarsi è necessario utilizzare l'endpoint di login.

### 4.4 Authentication – Login

**Metodo:** POST

**Percorso:** `/api/auth/login`

**Autenticazione:** Non richiesta.

**Descrizione:**

Permette a un utente già registrato di autenticarsi.

Il backend verifica l'indirizzo email e la password. Se le credenziali sono corrette, crea una nuova sessione e restituisce un access token e un refresh token.

**Richiesta:**

```http
POST /api/auth/login HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
```

```json
{
    "email": "mario@example.com",
    "password": "Password123"
}
```

**Schema utilizzato:** `LoginRequest`.

**Risposta positiva:**

Codice HTTP: `200 OK`

```json
{
    "access_token": "<access_token>",
    "refresh_token": "<refresh_token>",
    "token_type": "bearer"
}
```

**Possibili errori:**

| Codice | Significato | Condizione |
|---|---|---|
| `401 Unauthorized` | Credenziali non valide | Email inesistente o password errata |
| `422 Unprocessable Entity` | Dati non validi | Errore di validazione dei campi |

Il client deve conservare entrambi i token e utilizzare l'access token per le richieste protette.

### 4.5 Authentication – Rinnovo dei token

**Metodo:** POST

**Percorso:** `/api/auth/refresh`

**Autenticazione:** Non richiede un access token Bearer. Richiede un refresh token valido nel corpo della richiesta.

**Descrizione:**

Permette di ottenere una nuova coppia di token utilizzando il refresh token attualmente valido.

Il backend verifica la sessione, controlla che non sia scaduta o revocata e sostituisce il refresh token precedente con uno nuovo.

**Richiesta:**

```http
POST /api/auth/refresh HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
```

```json
{
    "refresh_token": "<refresh_token>"
}
```

**Schema utilizzato:** `RefreshRequest`.

**Risposta positiva:**

Codice HTTP: `200 OK`

```json
{
    "access_token": "<nuovo_access_token>",
    "refresh_token": "<nuovo_refresh_token>",
    "token_type": "bearer"
}
```

**Possibili errori:**

| Codice | Significato | Condizione |
|---|---|---|
| `401 Unauthorized` | Refresh token non valido | Token inesistente, scaduto o revocato |
| `422 Unprocessable Entity` | Dati non validi | Refresh token mancante o non valido rispetto allo schema |

Il client deve sostituire entrambi i token precedentemente memorizzati con quelli ricevuti.

Il vecchio refresh token non deve essere riutilizzato.

### 4.6 Authentication – Logout

**Metodo:** POST

**Percorso:** `/api/auth/logout`

**Autenticazione:** Non richiede un access token Bearer. Richiede il refresh token nel corpo della richiesta.

**Descrizione:**

Permette di revocare la sessione associata al refresh token.

Il backend individua la sessione e valorizza `data_revoca`. Se la sessione non esiste oppure è già stata revocata, l'operazione non produce ulteriori modifiche.

**Richiesta:**

```http
POST /api/auth/logout HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
```

```json
{
    "refresh_token": "<refresh_token>"
}
```

**Schema utilizzato:** `RefreshRequest`.

**Risposta positiva:**

Codice HTTP: `204 No Content`

La risposta non contiene un corpo JSON.

**Possibili errori:**

| Codice | Significato | Condizione |
|---|---|---|
| `422 Unprocessable Entity` | Dati non validi | Refresh token mancante o non valido rispetto allo schema |

Il client deve eliminare localmente i token dopo il logout.

La revoca impedisce il rinnovo della sessione tramite il refresh token. L'access token già emesso rimane valido fino alla propria scadenza.

### 4.7 Authentication – Profilo dell'utente autenticato

**Metodo:** GET

**Percorso:** `/api/auth/me`

**Autenticazione:** Richiesta.

**Descrizione:**

Restituisce le informazioni dell'utente associato all'access token utilizzato nella richiesta.

Il backend verifica il token Bearer, individua l'utente e restituisce i dati attraverso lo schema `UtenteResponse`.

**Richiesta:**

```http
GET /api/auth/me HTTP/1.1
Host: 127.0.0.1:8000
Authorization: Bearer <access_token>
```

**Risposta positiva:**

Codice HTTP: `200 OK`

```json
{
    "id_utente": 1,
    "nome": "Mario Rossi",
    "email": "mario@example.com",
    "data_creazione": "2026-12-19T10:00:00"
}
```

**Possibili errori:**

| Codice | Significato | Condizione |
|---|---|---|
| `401 Unauthorized` | Autenticazione non valida | Token mancante, non valido o scaduto |
| `422 Unprocessable Entity` | Parametri non validi | Errore di validazione della richiesta |

La risposta non contiene la password né il relativo hash.

### 4.8 Rifornimenti – Consultazione dei rifornimenti di un veicolo

**Metodo:** GET

**Percorso:** `/api/veicoli/{veicolo_id}/rifornimenti`

**Autenticazione:** Richiesta.

**Descrizione:**

Restituisce l'elenco dei rifornimenti e delle ricariche associati a un veicolo.

L'utente deve essere il proprietario del veicolo oppure un collaboratore con condivisione attiva.

**Parametri del percorso:**

| Parametro | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `veicolo_id` | int | Sì | Identificativo del veicolo |

**Richiesta:**

```http
GET /api/veicoli/1/rifornimenti HTTP/1.1
Host: 127.0.0.1:8000
Authorization: Bearer <access_token>
```

**Risposta positiva:**

Codice HTTP: `200 OK`

La risposta è un array di oggetti secondo lo schema `RifornimentoResponse`.

```json
[
    {
        "id_rifornimento": 1,
        "veicolo_id": 1,
        "created_by": 1,
        "data_ora": "2026-12-19T09:30:00",
        "tipo_alimentazione": 1,
        "importo_totale": "40.00",
        "quantita": "25.000",
        "unita_misura": "L",
        "prezzo_unitario": "1.6000",
        "chilometraggio": 125000,
        "km_ultimo_rifornimento": null,
        "completamento": "COMPLETO",
        "metodo_pagamento": "CARTA",
        "distributore": "Distributore esempio",
        "indirizzo": null,
        "identificativo_colonnina": null,
        "tipo_ricarica": null,
        "note": null,
        "created_at": "2026-12-19T09:35:00",
        "updated_at": "2026-12-19T09:35:00"
    }
]
```

L'esempio rappresenta la struttura della risposta. I valori effettivi dipendono dai dati presenti nel database.

**Possibili errori:**

| Codice | Significato | Condizione |
|---|---|---|
| `401 Unauthorized` | Autenticazione non valida | Token mancante, non valido o scaduto |
| `404 Not Found` | Risorsa non trovata o accesso non disponibile | Veicolo inesistente oppure utente senza accesso |
| `422 Unprocessable Entity` | Parametri non validi | Identificativo del veicolo non valido |

### 4.9 Rifornimenti – Creazione di un rifornimento

**Metodo:** POST

**Percorso:** `/api/veicoli/{veicolo_id}/rifornimenti`

**Autenticazione:** Richiesta.

**Descrizione:**

Permette di registrare un nuovo rifornimento o una nuova ricarica elettrica.

Il backend verifica l'accesso al veicolo, l'associazione dell'alimentazione e la coerenza dei dati ricevuti.

L'autore e il veicolo vengono determinati dal contesto della richiesta e non possono essere scelti liberamente dal client.

**Parametri del percorso:**

| Parametro | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `veicolo_id` | int | Sì | Identificativo del veicolo |

**Richiesta:**

```http
POST /api/veicoli/1/rifornimenti HTTP/1.1
Host: 127.0.0.1:8000
Authorization: Bearer <access_token>
Content-Type: application/json
```

```json
{
    "data_ora": "2026-12-19T09:30:00",
    "tipo_alimentazione": 1,
    "importo_totale": 40.00,
    "quantita": 25.000,
    "prezzo_unitario": 1.6000,
    "chilometraggio": 125000,
    "km_ultimo_rifornimento": null,
    "completamento": "COMPLETO",
    "metodo_pagamento": "CARTA",
    "distributore": "Distributore esempio",
    "indirizzo": null,
    "identificativo_colonnina": null,
    "tipo_ricarica": null,
    "note": null
}
```

**Schema utilizzato:** `RifornimentoCreate`.

**Risposta positiva:**

Codice HTTP: `201 Created`

La risposta contiene il rifornimento creato secondo lo schema `RifornimentoResponse`.

**Possibili errori:**

| Codice | Significato | Condizione |
|---|---|---|
| `401 Unauthorized` | Autenticazione non valida | Token mancante, non valido o scaduto |
| `404 Not Found` | Risorsa non trovata o accesso non disponibile | Veicolo inesistente, accesso non disponibile o alimentazione non associata |
| `422 Unprocessable Entity` | Dati non validi | Errore di validazione o violazione delle regole applicative |

### 4.10 Rifornimenti – Modifica di un rifornimento

**Metodo:** PATCH

**Percorso:** `/api/veicoli/{veicolo_id}/rifornimenti/{rifornimento_id}`

**Autenticazione:** Richiesta.

**Descrizione:**

Permette di modificare un rifornimento esistente.

L'aggiornamento utilizza il metodo PATCH: il client invia esclusivamente i campi che desidera modificare.

I campi omessi mantengono il valore attualmente memorizzato.

Il service verifica che il rifornimento appartenga al veicolo indicato e che l'utente disponga dei permessi necessari.

È possibile trasferire un rifornimento su un altro veicolo modificando il campo `veicolo_id`, purché l'utente abbia accesso sia al veicolo di origine sia a quello di destinazione.

**Parametri del percorso:**

| Parametro | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `veicolo_id` | int | Sì | Identificativo del veicolo di origine |
| `rifornimento_id` | int | Sì | Identificativo del rifornimento |

**Richiesta:**

```http
PATCH /api/veicoli/1/rifornimenti/1 HTTP/1.1
Host: 127.0.0.1:8000
Authorization: Bearer <access_token>
Content-Type: application/json
```

```json
{
    "importo_totale": 45.00,
    "quantita": 28.000
}
```

**Schema utilizzato:** `RifornimentoUpdate`.

**Risposta positiva:**

Codice HTTP: `200 OK`

La risposta contiene il rifornimento aggiornato secondo lo schema `RifornimentoResponse`.

**Possibili errori:**

| Codice | Significato | Condizione |
|---|---|---|
| `401 Unauthorized` | Autenticazione non valida | Token mancante, non valido o scaduto |
| `403 Forbidden` | Operazione non consentita | Il collaboratore tenta di modificare un rifornimento inserito da un altro utente |
| `404 Not Found` | Risorsa non trovata o accesso non disponibile | Veicolo, rifornimento o veicolo di destinazione non disponibile |
| `422 Unprocessable Entity` | Dati non validi | Errore di validazione o violazione delle regole applicative |

### 4.11 Rifornimenti – Eliminazione di un rifornimento

**Metodo:** DELETE

**Percorso:** `/api/veicoli/{veicolo_id}/rifornimenti/{rifornimento_id}`

**Autenticazione:** Richiesta.

**Descrizione:**

Permette di eliminare un rifornimento associato a un veicolo.

L'eliminazione è consentita esclusivamente al proprietario del veicolo.

Il collaboratore non può eliminare rifornimenti, nemmeno quelli inseriti personalmente.

**Parametri del percorso:**

| Parametro | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `veicolo_id` | int | Sì | Identificativo del veicolo |
| `rifornimento_id` | int | Sì | Identificativo del rifornimento |

**Richiesta:**

```http
DELETE /api/veicoli/1/rifornimenti/1 HTTP/1.1
Host: 127.0.0.1:8000
Authorization: Bearer <access_token>
```

**Risposta positiva:**

Codice HTTP: `204 No Content`

La risposta non contiene un corpo JSON.

**Possibili errori:**

| Codice | Significato | Condizione |
|---|---|---|
| `401 Unauthorized` | Autenticazione non valida | Token mancante, non valido o scaduto |
| `403 Forbidden` | Operazione non consentita | L'utente è un collaboratore e non il proprietario |
| `404 Not Found` | Risorsa non trovata o accesso non disponibile | Veicolo o rifornimento inesistente oppure non disponibile |
| `422 Unprocessable Entity` | Parametri non validi | Identificativi non validi |

## 5. Codici di stato HTTP

Gli endpoint attualmente implementati possono utilizzare i seguenti codici HTTP:

| Codice | Significato | Utilizzo |
|---|---|---|
| `200 OK` | Richiesta completata correttamente | Consultazione, login, rinnovo token e aggiornamento |
| `201 Created` | Risorsa creata correttamente | Registrazione utente e creazione rifornimento |
| `204 No Content` | Operazione completata senza contenuto di risposta | Logout ed eliminazione rifornimento |
| `401 Unauthorized` | Autenticazione non valida | Token assente, non valido o scaduto; credenziali errate |
| `403 Forbidden` | Operazione non consentita | Utente autenticato senza permessi sufficienti |
| `404 Not Found` | Risorsa non trovata | Risorsa inesistente o accesso non disponibile secondo il service |
| `409 Conflict` | Conflitto | Indirizzo email già registrato |
| `422 Unprocessable Entity` | Richiesta non valida | Errore di validazione dei dati o delle regole applicative |
| `503 Service Unavailable` | Servizio non disponibile | Errore durante la verifica della connessione al database |

FastAPI utilizza HTTP `422` per gli errori di validazione delle richieste. Gli errori applicativi vengono invece gestiti dai service e restituiti attraverso le eccezioni HTTP previste.

## 6. Documentazione interattiva

FastAPI genera automaticamente una documentazione interattiva basata sullo standard OpenAPI.

È disponibile all'indirizzo:

`http://127.0.0.1:8000/docs`

Attraverso Swagger UI è possibile:

- Consultare gli endpoint disponibili.
- Visualizzare i metodi HTTP.
- Leggere le descrizioni delle operazioni.
- Consultare gli schemi delle richieste e delle risposte.
- Eseguire richieste direttamente dal browser.
- Consultare i codici di stato restituiti dal server.
- Inserire un access token Bearer per provare gli endpoint protetti.

È inoltre disponibile la documentazione alternativa:

`http://127.0.0.1:8000/redoc`

La specifica OpenAPI in formato JSON è disponibile all'indirizzo:

`http://127.0.0.1:8000/openapi.json`

## 7. Schemi Pydantic

Gli schemi Pydantic definiscono la struttura dei dati utilizzati dal backend per validare le richieste e costruire le risposte JSON.

Gli schemi sono organizzati nella directory:

`backend/app/schemas/`

### 7.1 Utente

File: `app/schemas/utente.py`

#### UtenteCreate

Schema utilizzato per la registrazione di un nuovo utente.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `nome` | str | Sì | Da 1 a 100 caratteri |
| `email` | EmailStr | Sì | Indirizzo email valido |
| `password` | str | Sì | Da 8 a 128 caratteri |

La password viene ricevuta dal backend per la successiva elaborazione e memorizzazione sotto forma di hash Argon2. Non deve essere salvata in chiaro nel database.

#### UtenteResponse

Schema utilizzato per restituire i dati di un utente.

| Campo | Tipo | Descrizione |
|---|---|---|
| `id_utente` | int | Identificativo dell'utente |
| `nome` | str | Nome dell'utente |
| `email` | EmailStr | Indirizzo email |
| `data_creazione` | datetime | Data di creazione dell'account |

La risposta non contiene la password né il relativo hash.

Lo schema utilizza `ConfigDict(from_attributes=True)` per consentire la conversione diretta dagli oggetti ORM SQLAlchemy.

### 7.2 Autenticazione

File: `app/schemas/auth.py`

#### LoginRequest

Schema utilizzato per validare le credenziali di accesso.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `email` | EmailStr | Sì | Indirizzo email valido |
| `password` | str | Sì | Da 8 a 128 caratteri |

#### RefreshRequest

Schema utilizzato per le operazioni di rinnovo e revoca delle sessioni.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `refresh_token` | str | Sì | Stringa non vuota |

#### TokenResponse

Schema utilizzato per restituire la coppia di token.

| Campo | Tipo | Descrizione |
|---|---|---|
| `access_token` | str | JWT utilizzato per autenticare le richieste |
| `refresh_token` | str | Token utilizzato per rinnovare la sessione |
| `token_type` | str | Tipologia del token, valore predefinito `bearer` |

### 7.3 Veicolo

File: `app/schemas/veicolo.py`

#### VeicoloCreate

Schema utilizzato per la creazione di un nuovo veicolo.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `nome_personalizzato` | str | Sì | Da 1 a 100 caratteri |
| `marca` | str | Sì | Da 1 a 100 caratteri |
| `modello` | str | Sì | Da 1 a 100 caratteri |
| `targa` | str \| None | No | Massimo 20 caratteri |
| `anno` | int \| None | No | Valore minimo 1886 |
| `chilometraggio` | int \| None | No | Valore maggiore o uguale a 0 |
| `alimentazioni` | list[int] | Sì | Deve contenere almeno un ID |

L'identificativo del proprietario non viene ricevuto dal client. Viene determinato dal backend in base all'utente autenticato.

Il service dovrà verificare che tutti gli identificativi delle alimentazioni ricevuti esistano nel database.

#### VeicoloUpdate

Schema utilizzato per modificare i dati di un veicolo.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `nome_personalizzato` | str \| None | No | Da 1 a 100 caratteri; non può essere NULL se inviato |
| `marca` | str \| None | No | Da 1 a 100 caratteri; non può essere NULL se inviata |
| `modello` | str \| None | No | Da 1 a 100 caratteri; non può essere NULL se inviato |
| `targa` | str \| None | No | Massimo 20 caratteri; può essere NULL |
| `anno` | int \| None | No | Valore minimo 1886; può essere NULL |
| `chilometraggio` | int \| None | No | Valore maggiore o uguale a 0; può essere NULL |
| `alimentazioni` | list[int] \| None | No | Se inviata, deve contenere almeno un ID |

Lo schema applica le seguenti regole:

- Deve essere specificato almeno un campo da modificare.
- I campi `nome_personalizzato`, `marca`, `modello` e `alimentazioni` non possono essere impostati a NULL.
- I campi facoltativi `targa`, `anno` e `chilometraggio` possono essere impostati a NULL.
- Se `alimentazioni` viene specificato, deve contenere almeno un identificativo.

La distinzione tra campo omesso e campo esplicitamente impostato a NULL viene gestita attraverso `model_fields_set`.

#### VeicoloResponse

Schema utilizzato per restituire i dati di un veicolo.

| Campo | Tipo | Descrizione |
|---|---|---|
| `id_veicolo` | int | Identificativo del veicolo |
| `nome_personalizzato` | str | Nome assegnato al veicolo |
| `marca` | str | Marca |
| `modello` | str | Modello |
| `targa` | str \| None | Targa |
| `anno` | int \| None | Anno di immatricolazione |
| `chilometraggio` | int \| None | Chilometraggio attuale |
| `data_creazione` | datetime | Data di registrazione |

Lo schema utilizza `ConfigDict(from_attributes=True)`.

### 7.4 Alimentazione

File: `app/schemas/alimentazione.py`

Le tipologie di alimentazione sono gestite centralmente dal backend. Non è prevista, al momento, la modifica diretta di queste informazioni da parte degli utenti.

#### AlimentazioneCreate

Schema utilizzato per la creazione di una tipologia di alimentazione.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `nome` | str | Sì | Da 1 a 50 caratteri |
| `unita_predefinita` | str | Sì | Da 1 a 10 caratteri |

#### AlimentazioneResponse

Schema utilizzato per restituire i dati di una tipologia di alimentazione.

| Campo | Tipo | Descrizione |
|---|---|---|
| `id_alimentazione` | int | Identificativo dell'alimentazione |
| `nome` | str | Nome della tipologia |
| `unita_predefinita` | str | Unità di misura predefinita |

Lo schema utilizza `ConfigDict(from_attributes=True)`.

### 7.5 Condivisione

File: `app/schemas/condivisione.py`

La condivisione permette al proprietario di un veicolo di invitare un altro utente a collaborare.

Il sistema prevede esclusivamente il ruolo `COLLABORATORE`.

#### CondivisioneCreate

Schema utilizzato per inviare un invito a un utente.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `email` | EmailStr | Sì | Indirizzo email valido |

Il client invia esclusivamente l'indirizzo email dell'utente da invitare.

Il backend dovrà:

- Individuare l'utente attraverso il suo indirizzo email.
- Verificare che l'utente esista.
- Verificare che il richiedente sia proprietario del veicolo.
- Impostare il ruolo `COLLABORATORE`.
- Impostare lo stato iniziale `IN_ATTESA`.
- Generare automaticamente `data_invito`.

Se l'account associato all'indirizzo email non esiste, il backend dovrà restituire un errore.

#### CondivisioneResponse

Schema utilizzato per restituire i dati di una condivisione.

| Campo | Tipo | Descrizione |
|---|---|---|
| `id_condivisione` | int | Identificativo della condivisione |
| `utente_id` | int | Identificativo dell'utente invitato |
| `veicolo_id` | int | Identificativo del veicolo condiviso |
| `ruolo` | str | Ruolo assegnato |
| `stato` | str | Stato della condivisione |
| `data_invito` | datetime | Data e ora di invio dell'invito |
| `data_inizio` | datetime \| None | Data di attivazione |
| `data_fine` | datetime \| None | Data di revoca |

Lo schema utilizza `ConfigDict(from_attributes=True)`.

Non è previsto uno schema generico `CondivisioneUpdate`: le modifiche allo stato vengono gestite attraverso operazioni applicative specifiche, come accettazione, revoca e ripristino.

### 7.6 Rifornimento

File: `app/schemas/rifornimento.py`

Il sistema gestisce sia i rifornimenti tradizionali sia le ricariche elettriche attraverso un'unica entità.

Gli schemi Pydantic `RifornimentoCreate`, `RifornimentoUpdate` e `RifornimentoResponse` sono implementati e sottoposti a test. Sono inoltre implementati e testati il repository, il service e i relativi endpoint REST.

#### RifornimentoCreate

Schema utilizzato per la registrazione di un nuovo rifornimento o di una nuova ricarica.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `data_ora` | datetime | Sì | Data e ora dell'operazione |
| `tipo_alimentazione` | int | Sì | Valore maggiore di 0 |
| `importo_totale` | Decimal | Sì | Valore ≥ 0, massimo 12 cifre totali e 2 decimali |
| `quantita` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 3 decimali |
| `prezzo_unitario` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 4 decimali |
| `chilometraggio` | int | Sì | Valore ≥ 0 |
| `km_ultimo_rifornimento` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 3 decimali |
| `completamento` | Literal | No | `COMPLETO`, `PARZIALE`, `NON_SPECIFICATO`; valore predefinito `NON_SPECIFICATO` |
| `metodo_pagamento` | Literal \| None | No | `CONTANTI`, `CARTA`, `APP`, `ALTRO`, `NON_SPECIFICATO` oppure NULL |
| `distributore` | str \| None | No | Massimo 150 caratteri |
| `indirizzo` | str \| None | No | Massimo 255 caratteri |
| `identificativo_colonnina` | str \| None | No | Massimo 100 caratteri |
| `tipo_ricarica` | Literal \| None | No | `CASA`, `COLONNINA` oppure NULL |
| `note` | str \| None | No | Testo libero |

I campi obbligatori devono essere presenti nella richiesta. I campi facoltativi possono essere omessi oppure impostati esplicitamente a NULL.

Il campo `importo_totale` rappresenta l'importo effettivamente pagato e deve essere sempre fornito.

La quantità è obbligatoria per le alimentazioni non elettriche, mentre può essere omessa per quelle elettriche. Il prezzo unitario può essere omesso.

Il campo `km_ultimo_rifornimento` è facoltativo e permette di specificare il chilometraggio del precedente rifornimento.

Gli identificativi dell'utente autore (`created_by`) e del veicolo vengono determinati dal backend in base al contesto della richiesta e non sono campi modificabili attraverso questo schema.

#### RifornimentoUpdate

Schema utilizzato per validare i dati di aggiornamento di un rifornimento tramite PATCH.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `veicolo_id` | int \| None | No | Maggiore di 0; non può essere NULL se inviato |
| `data_ora` | datetime \| None | No | Non può essere NULL se inviata |
| `tipo_alimentazione` | int \| None | No | Maggiore di 0; non può essere NULL se inviato |
| `importo_totale` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 2 decimali; non può essere NULL se inviato |
| `quantita` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 3 decimali; può essere NULL |
| `prezzo_unitario` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 4 decimali; può essere NULL |
| `chilometraggio` | int \| None | No | Valore ≥ 0; non può essere NULL se inviato |
| `km_ultimo_rifornimento` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 3 decimali; può essere NULL |
| `completamento` | Literal \| None | No | `COMPLETO`, `PARZIALE`, `NON_SPECIFICATO`; non può essere NULL se inviato |
| `metodo_pagamento` | Literal \| None | No | `CONTANTI`, `CARTA`, `APP`, `ALTRO`, `NON_SPECIFICATO`, oppure NULL |
| `distributore` | str \| None | No | Massimo 150 caratteri; può essere NULL |
| `indirizzo` | str \| None | No | Massimo 255 caratteri; può essere NULL |
| `identificativo_colonnina` | str \| None | No | Massimo 100 caratteri; può essere NULL |
| `tipo_ricarica` | Literal \| None | No | `CASA`, `COLONNINA`, oppure NULL |
| `note` | str \| None | No | Testo libero, oppure NULL |

**Comportamento degli aggiornamenti:**

- Deve essere specificato almeno un campo nella richiesta.
- I campi omessi mantengono il valore attualmente memorizzato.
- I campi facoltativi possono essere impostati esplicitamente a NULL.
- I campi `veicolo_id`, `data_ora`, `tipo_alimentazione`, `importo_totale`, `chilometraggio` e `completamento` non possono essere impostati a NULL.
- I valori numerici devono rispettare i vincoli di validazione indicati nella tabella.
- `veicolo_id` e `tipo_alimentazione` sono modificabili.
- `unita_misura` non è modificabile direttamente: viene derivata dall'alimentazione.
- `created_by` rimane invariato e identifica l'autore originale del rifornimento.
- `created_at` e `updated_at` non sono modificabili tramite questo schema.

La distinzione tra campi omessi e campi esplicitamente impostati a NULL viene gestita attraverso `model_fields_set`. Per applicare le modifiche il service utilizza `model_dump(exclude_unset=True)`.

Il validator `validate_update` verifica che almeno un campo sia stato specificato e impedisce che i sei campi obbligatori vengano impostati esplicitamente a NULL.

#### RifornimentoResponse

Schema utilizzato per restituire i dati di un rifornimento.

| Campo | Tipo | Descrizione |
|---|---|---|
| `id_rifornimento` | int | Identificativo del rifornimento |
| `veicolo_id` | int | Identificativo del veicolo |
| `created_by` | int | Identificativo dell'utente che ha registrato l'operazione |
| `data_ora` | datetime | Data e ora dell'operazione |
| `tipo_alimentazione` | int | Identificativo dell'alimentazione |
| `importo_totale` | Decimal | Importo effettivamente pagato |
| `quantita` | Decimal \| None | Quantità acquistata o erogata |
| `unita_misura` | str \| None | Unità di misura |
| `prezzo_unitario` | Decimal \| None | Prezzo per unità |
| `chilometraggio` | int | Chilometraggio del veicolo |
| `km_ultimo_rifornimento` | Decimal \| None | Chilometraggio del precedente rifornimento |
| `completamento` | str | Stato di completamento |
| `metodo_pagamento` | str \| None | Metodo di pagamento |
| `distributore` | str \| None | Distributore o operatore |
| `indirizzo` | str \| None | Indirizzo del luogo dell'operazione |
| `identificativo_colonnina` | str \| None | Identificativo della colonnina |
| `tipo_ricarica` | str \| None | Tipologia di ricarica |
| `note` | str \| None | Annotazioni aggiuntive |
| `created_at` | datetime | Data e ora di creazione del record |
| `updated_at` | datetime | Data e ora dell'ultimo aggiornamento |

Lo schema utilizza `ConfigDict(from_attributes=True)` per consentire la conversione diretta dagli oggetti ORM SQLAlchemy.

I campi `completamento`, `metodo_pagamento` e `tipo_ricarica` sono dichiarati come stringhe e non utilizzano `Literal` nello schema di risposta. La coerenza dei valori restituiti viene garantita dai vincoli del modello e dalle regole applicative.

#### Regole applicative del service

File: `app/services/rifornimento_service.py`

Il service gestisce le operazioni sui rifornimenti e applica i controlli di accesso, coerenza dei dati e autorizzazione.

**Controllo degli accessi**

- Il proprietario può accedere ai rifornimenti del proprio veicolo.
- Il collaboratore può accedere ai rifornimenti soltanto quando la condivisione è nello stato `ATTIVA`.
- Un veicolo inesistente o non accessibile restituisce HTTP 404.
- Un utente non può modificare i rifornimenti creati da altri collaboratori.
- Soltanto il proprietario può eliminare i rifornimenti.

**Controllo dell'alimentazione**

L'alimentazione deve esistere ed essere associata al veicolo interessato.

Se l'alimentazione non esiste viene restituito HTTP 404. Se esiste ma non è associata al veicolo viene restituito HTTP 400.

**Regole per le alimentazioni**

- Le alimentazioni non elettriche richiedono obbligatoriamente la quantità.
- Le alimentazioni elettriche possono essere registrate senza quantità.
- Il tipo di ricarica è ammesso soltanto per le alimentazioni elettriche.
- Il tipo di ricarica può essere NULL anche per un'alimentazione elettrica.
- L'unità di misura viene ricavata dall'alimentazione associata.

**Calcoli economici**

Durante la creazione, se viene specificata la quantità, il prezzo unitario viene calcolato automaticamente a partire dall'importo totale e dalla quantità.

Durante la modifica:

| Campi modificati insieme | Operazione |
|---|---|
| `importo_totale` e `quantita` | Ricalcolo del prezzo unitario |
| `prezzo_unitario` e `quantita` | Ricalcolo dell'importo totale |
| Solo `importo_totale` | Nessun ricalcolo automatico |
| Solo `quantita` | Nessun ricalcolo automatico |
| Solo `prezzo_unitario` | Nessun ricalcolo automatico |

Gli arrotondamenti utilizzano `ROUND_HALF_UP`:
- Prezzo unitario: 4 cifre decimali.
- Importo totale: 2 cifre decimali.

La quantità pari a zero non permette di effettuare i calcoli economici.

**Spostamento tra veicoli**

È possibile modificare il `veicolo_id` di un rifornimento.

Il service verifica che:
- L'utente abbia accesso al veicolo di destinazione.
- L'alimentazione del rifornimento sia associata al veicolo di destinazione.
- L'unità di misura venga aggiornata in base alla nuova alimentazione.

**Gestione del tipo di ricarica**

Se un rifornimento passa a un'alimentazione non elettrica, il precedente tipo di ricarica viene eliminato automaticamente, purché non venga inviato esplicitamente un nuovo valore non nullo.

**Gestione delle transazioni**

Le operazioni di creazione, modifica ed eliminazione utilizzano commit e rollback per gestire le transazioni del database.

### 7.7 Categoria di spesa

File: `app/schemas/categoria_spesa.py`

Le categorie possono essere predefinite dal sistema oppure personalizzate dagli utenti.

#### CategoriaSpesaCreate

Schema utilizzato per creare una categoria o una sottocategoria.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `nome` | str | Sì | Da 1 a 200 caratteri |
| `descrizione` | str \| None | No | Testo facoltativo |
| `categoria_padre_id` | int \| None | No | Identificativo positivo della categoria padre |

`utente_id` non viene ricevuto dal client. Il backend lo determina in base all'utente autenticato.

- `categoria_padre_id = NULL`: categoria principale.
- `categoria_padre_id` valorizzato: sottocategoria.

#### CategoriaSpesaResponse

Schema utilizzato per restituire i dati di una categoria.

| Campo | Tipo | Descrizione |
|---|---|---|
| `id_categoria` | int | Identificativo della categoria |
| `utente_id` | int \| None | Proprietario della categoria; NULL per le categorie predefinite |
| `categoria_padre_id` | int \| None | Identificativo della categoria padre |
| `nome` | str | Nome della categoria |
| `descrizione` | str \| None | Descrizione facoltativa |

Lo schema utilizza `ConfigDict(from_attributes=True)`.

#### Regole di gestione delle categorie

Le categorie predefinite appartengono al sistema e hanno `utente_id = NULL`. Le categorie personalizzate appartengono all'utente che le crea.

Le regole implementate nel service consentono:

- La creazione di categorie principali personalizzate.
- La creazione di sottocategorie sotto categorie predefinite.
- La creazione di sottocategorie sotto categorie personalizzate appartenenti allo stesso utente.

Non è consentito creare sottocategorie sotto categorie personalizzate appartenenti ad altri utenti.

Il service verifica inoltre:

- L'esistenza della categoria padre.
- La proprietà della categoria padre.
- Il rispetto della gerarchia massima di due livelli.
- L'unicità del nome nell'ambito dello stesso utente e della stessa categoria padre.
- La coerenza dei dati prima del salvataggio.

Il vincolo UNIQUE del database è definito sui campi `utente_id`, `categoria_padre_id` e `nome`. Poiché MariaDB consente più valori NULL all'interno di un vincolo UNIQUE composto, il service esegue anche i controlli applicativi necessari per i casi interessati.

Il confronto dei nomi è configurato per essere case-insensitive e accent-sensitive. Il service gestisce inoltre la rimozione degli spazi esterni dal nome prima del salvataggio.

**Stato dell'implementazione:** schema, repository, service e test implementati. Non è ancora disponibile un endpoint REST per la gestione delle categorie.

### 7.8 Spesa

File: `app/schemas/spesa.py`

#### SpesaCreate

Schema utilizzato per la creazione di una nuova spesa.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `categoria_id` | int | Sì | Identificativo maggiore di 0 |
| `importo` | Decimal | Sì | Valore ≥ 0, massimo 12 cifre totali e 2 decimali |
| `data_spesa` | date | Sì | Data della spesa |
| `descrizione` | str \| None | No | Testo facoltativo |

`veicolo_id` e `utente_id` non vengono ricevuti dal client. Sono determinati dal backend in base al veicolo della richiesta e all'utente autenticato.

#### SpesaUpdate

Schema utilizzato per validare i dati di aggiornamento di una spesa tramite PATCH.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `categoria_id` | int \| None | No | Maggiore di 0; non può essere NULL se inviato |
| `importo` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 2 decimali; non può essere NULL se inviato |
| `data_spesa` | date \| None | No | Non può essere NULL se inviata |
| `descrizione` | str \| None | No | Testo facoltativo; può essere NULL |

**Comportamento degli aggiornamenti:**

- Deve essere specificato almeno un campo da modificare.
- I campi omessi mantengono il valore attualmente memorizzato.
- `categoria_id`, `importo` e `data_spesa` non possono essere impostati a NULL.
- `descrizione` può essere impostata a NULL.
- `categoria_id` deve essere positivo.
- `importo` deve essere non negativo e rispettare la precisione `Numeric(12,2)`.

La distinzione tra campi omessi e campi esplicitamente impostati a NULL viene gestita attraverso `model_fields_set`. Per applicare le modifiche il service utilizza `model_dump(exclude_unset=True)`.

#### SpesaResponse

Schema utilizzato per restituire i dati di una spesa.

| Campo | Tipo | Descrizione |
|---|---|---|
| `id_spesa` | int | Identificativo della spesa |
| `veicolo_id` | int | Identificativo del veicolo |
| `utente_id` | int | Identificativo dell'utente che ha inserito la spesa |
| `categoria_id` | int | Identificativo della categoria |
| `importo` | Decimal | Importo della spesa |
| `data_spesa` | date | Data della spesa |
| `descrizione` | str \| None | Descrizione facoltativa |

Lo schema utilizza `ConfigDict(from_attributes=True)`.

#### Regole di autorizzazione

| Operazione | Proprietario | Collaboratore |
|---|---|---|
| Visualizzare | Tutte le spese del veicolo | Tutte le spese del veicolo |
| Creare | Sì | Sì |
| Modificare | Tutte le spese del veicolo | Solo le proprie |
| Eliminare | Tutte le spese del veicolo | Solo le proprie |

Il proprietario può modificare ed eliminare qualsiasi spesa associata al proprio veicolo, indipendentemente dall'utente che l'ha inserita.

Il collaboratore può modificare tutti i campi e cancellare esclusivamente le spese da lui inserite. Non sono previste limitazioni particolari sui campi modificabili, compresa la categoria.

#### Controlli applicativi implementati nel service

Il service verifica:

- Che il veicolo esista e che l'utente abbia accesso.
- Che `veicolo_id` e `utente_id` siano assegnati dal backend durante la creazione.
- Che la categoria selezionata esista.
- Che la categoria sia predefinita oppure personalizzata e appartenente all'utente.
- Che non venga utilizzata una categoria personalizzata appartenente a un altro utente.
- Che la categoria sia valida anche quando viene modificata.
- Che il proprietario possa modificare ed eliminare tutte le spese del proprio veicolo.
- Che il collaboratore possa modificare ed eliminare esclusivamente le spese inserite personalmente.

Le operazioni di creazione, modifica ed eliminazione vengono gestite attraverso transazioni. In caso di errore il service esegue il rollback.

**Stato dell'implementazione:** schemi, repository, service e test implementati. Non sono ancora disponibili gli endpoint REST corrispondenti.

## 8. Stato degli schemi, repository, service ed endpoint

Gli schemi Pydantic attualmente realizzati sono:

| Entità | Schema di creazione | Schema di modifica | Schema di risposta |
|---|---|---|---|
| Utente | `UtenteCreate` | Non previsto attualmente | `UtenteResponse` |
| Autenticazione | `LoginRequest`, `RefreshRequest` | Non previsto | `TokenResponse` |
| Veicolo | `VeicoloCreate` | `VeicoloUpdate` | `VeicoloResponse` |
| Alimentazione | `AlimentazioneCreate` | Non previsto attualmente | `AlimentazioneResponse` |
| Condivisione | `CondivisioneCreate` | Operazioni specifiche | `CondivisioneResponse` |
| Rifornimento | `RifornimentoCreate` | `RifornimentoUpdate` | `RifornimentoResponse` |
| Categoria di spesa | `CategoriaSpesaCreate` | Non previsto attualmente | `CategoriaSpesaResponse` |
| Spesa | `SpesaCreate` | `SpesaUpdate` | `SpesaResponse` |

Gli schemi sono stati creati e sottoposti a verifiche di validazione.

Lo stato attuale dei livelli applicativi è il seguente:

| Entità | Schemi | Repository | Service | Endpoint REST |
|---|---|---|---|---|
| Utente e autenticazione | Implementati | Accesso tramite SQLAlchemy nel service | Implementato e testato | Implementati |
| Veicolo | Implementati | Da implementare | Da implementare | Da implementare |
| Alimentazione | Implementati | Da implementare | Da implementare | Da implementare |
| Condivisione | Implementati | Modello ORM disponibile | Da implementare | Da implementare |
| Rifornimento | Implementati | Implementato | Implementato e testato | Implementati |
| Categoria di spesa | Implementati | Implementato | Implementato e testato | Da implementare |
| Spesa | Implementati | Implementato | Implementato e testato | Da implementare |

Sono inoltre presenti gli endpoint di controllo:

- `GET /health`
- `GET /health/database`

Gli endpoint di autenticazione attualmente disponibili sono:

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/refresh`
- `POST /api/auth/logout`
- `GET /api/auth/me`

Gli endpoint per i rifornimenti attualmente disponibili sono:

- `GET /api/veicoli/{veicolo_id}/rifornimenti`
- `POST /api/veicoli/{veicolo_id}/rifornimenti`
- `PATCH /api/veicoli/{veicolo_id}/rifornimenti/{rifornimento_id}`
- `DELETE /api/veicoli/{veicolo_id}/rifornimenti/{rifornimento_id}`

Devono ancora essere progettati e realizzati:

- Gli endpoint CRUD per i veicoli.
- Gli endpoint per la consultazione delle alimentazioni.
- Gli endpoint per la gestione degli inviti e delle condivisioni.
- Gli endpoint per la gestione delle categorie di spesa.
- Gli endpoint per la gestione delle spese.
- Gli endpoint per la gestione delle manutenzioni.
- Gli endpoint per la gestione dei promemoria.
- Gli endpoint per la consultazione delle statistiche.
- Gli endpoint necessari alla sincronizzazione dei dati con l'applicazione Android.

La progettazione degli schemi e l'implementazione dei relativi service non implicano che le funzionalità siano già accessibili attraverso richieste HTTP.

Gli endpoint futuri dovranno integrare i service, le dipendenze per il database e i controlli di autenticazione e autorizzazione.

## 9. Documentazione e sicurezza

Le richieste agli endpoint protetti devono essere autenticate mediante access token Bearer.

Il backend deve mantenere riservati:

- Il segreto utilizzato per firmare i JWT.
- Le password degli utenti.
- I refresh token originali.
- Le credenziali di accesso al database.

Le password vengono memorizzate mediante hash Argon2. I refresh token vengono memorizzati mediante hash SHA-256.

Le variabili di configurazione contenenti segreti e credenziali devono essere conservate in file non versionati e non devono essere incluse nel repository pubblico.

In ambiente di produzione l'API dovrà essere esposta tramite HTTPS.

## 10. Aggiornamento del documento

La documentazione deve essere aggiornata ogni volta che vengono aggiunti, modificati o rimossi:

- Endpoint.
- Metodi HTTP.
- Parametri di richiesta.
- Schemi Pydantic.
- Repository e service.
- Formati delle risposte.
- Codici di stato HTTP.
- Regole di validazione.
- Regole applicative e autorizzazioni.
- Comportamenti relativi alle transazioni e alla gestione degli errori.
- Meccanismi di autenticazione e gestione delle sessioni.

La documentazione degli endpoint deve rimanere coerente con il codice effettivamente implementato.

Gli elementi ancora in fase di progettazione devono essere identificati come tali e non descritti come funzionalità già disponibili.

**Stato del documento:** aggiornato – 19 dicembre 2026.