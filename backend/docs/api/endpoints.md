# Documentazione API REST – CarbuLog

**Percorso:** `backend/docs/api/endpoints.md`  
**Versione API:** 1.0.0  
**Stato:** backend in sviluppo; autenticazione, veicoli, condivisioni, rifornimenti, categorie di spesa, spese, manutenzioni e promemoria implementati e sottoposti a test.

---

## 1. Introduzione

Il backend di CarbuLog espone un'API REST realizzata con FastAPI.

L'API permette ai client, tra cui l'applicazione Android, di comunicare con il server attraverso richieste HTTP. Le risposte utilizzano il formato JSON, salvo gli endpoint che non restituiscono un corpo.

La validazione delle richieste e delle risposte viene gestita attraverso schemi Pydantic. Le regole applicative e i controlli di autorizzazione sono implementati nei service e nelle dipendenze del backend.

Gli endpoint protetti utilizzano l'autenticazione HTTP Bearer tramite access token JWT.

## 2. Informazioni generali

| Proprietà | Valore |
|---|---|
| Nome API | CarbuLog API |
| Versione | 1.0.0 |
| Framework | FastAPI |
| Database | MariaDB |
| ORM | SQLAlchemy 2 |
| Protocollo in sviluppo | HTTP |
| Formato delle risposte | JSON |
| Porta di sviluppo | 8000 |
| Documentazione interattiva | `/docs` |
| Documentazione alternativa | `/redoc` |
| Specifica OpenAPI | `/openapi.json` |

URL base dell'ambiente locale:

`http://127.0.0.1:8000`

In produzione l'API dovrà essere esposta attraverso HTTPS.

## 3. Autenticazione

Il sistema utilizza due tipologie di token:

- **Access token:** JWT firmato dal backend, utilizzato per autenticare le richieste.
- **Refresh token:** token opaco utilizzato per ottenere una nuova coppia di token senza effettuare nuovamente il login.

### 3.1 Access token

L'access token viene generato dopo un login oppure dopo il rinnovo della sessione tramite refresh token.

| Proprietà | Valore |
|---|---|
| Formato | JWT |
| Algoritmo di firma | HS256 |
| Durata predefinita | 15 minuti |
| Identificativo utente | Claim `sub` |
| Tipo di token | `access` |

Il payload contiene:

- `sub`: identificativo dell'utente, rappresentato come stringa.
- `iat`: data e ora di emissione.
- `exp`: data e ora di scadenza.
- `type`: tipologia del token, impostata a `access`.

Il segreto utilizzato per firmare il JWT è configurato sul backend e non deve essere comunicato al client.

### 3.2 Refresh token

Il refresh token viene generato durante il login e nuovamente durante ogni operazione di rinnovo.

| Proprietà | Valore |
|---|---|
| Formato | Token opaco casuale |
| Generazione | `secrets.token_urlsafe(64)` |
| Memorizzazione nel database | Hash SHA-256 |
| Durata predefinita | 30 giorni |

Il token originale non viene memorizzato in chiaro nel database.

A ogni rinnovo il backend verifica la sessione, genera un nuovo refresh token e sostituisce il precedente hash. Il token precedente non è più utilizzabile.

### 3.3 Invio dell'access token

Gli endpoint protetti richiedono il token nell'header HTTP:

```http
Authorization: Bearer <access_token>
```

Il backend verifica la firma, la scadenza, il tipo di token, la presenza del claim `sub` e l'esistenza dell'utente.

In caso di autenticazione non valida viene restituito `401 Unauthorized`.

### 3.4 Gestione delle sessioni

Le sessioni sono memorizzate nella tabella `sessione`.

Il refresh token viene memorizzato esclusivamente tramite hash SHA-256.

Il logout revoca la sessione associata al refresh token.

La revoca impedisce il rinnovo della sessione, ma un access token già emesso può rimanere utilizzabile fino alla propria scadenza.

## 4. Endpoint disponibili

Gli endpoint implementati sono suddivisi nelle seguenti categorie:

- Health: verifica dello stato dell'API e della connessione al database.
- Authentication: registrazione, login, rinnovo dei token, logout e profilo utente.
- Veicoli: consultazione, creazione, modifica ed eliminazione dei veicoli.
- Condivisioni: invio e gestione degli inviti, consultazione delle condivisioni ricevute, accettazione, revoca e ripristino.
- Rifornimenti: consultazione, creazione, modifica ed eliminazione dei rifornimenti e delle ricariche.
- Categorie di spesa: consultazione e creazione delle categorie personali.
- Spese: consultazione, creazione, modifica ed eliminazione delle spese associate ai veicoli.
- Manutenzioni: consultazione, creazione, modifica ed eliminazione degli interventi di manutenzione.
- Promemoria: consultazione, creazione, modifica ed eliminazione dei promemoria associati ai veicoli.

### 4.1 Health – Stato dell'API

**Metodo:** GET  
**Percorso:** `/health`  
**Autenticazione:** non richiesta.

Verifica che il backend FastAPI sia operativo.

**Risposta:** `200 OK`

```json
{
    "status": "ok",
    "application": "CarbuLog API"
}
```

Questo endpoint non verifica la connessione al database.

### 4.2 Health – Connessione al database

**Metodo:** GET  
**Percorso:** `/health/database`  
**Autenticazione:** non richiesta.

Verifica la connessione a MariaDB attraverso SQLAlchemy, eseguendo una query equivalente a `SELECT 1`.

**Risposta positiva:** `200 OK`

```json
{
    "status": "ok",
    "database": "connected",
    "test_query": 1
}
```

**Risposta negativa:** `503 Service Unavailable`

```json
{
    "detail": "Database connection failed"
}
```

### 4.3 Authentication – Registrazione

**Metodo:** POST  
**Percorso:** `/api/auth/register`  
**Autenticazione:** non richiesta.

Crea un nuovo account CarbuLog.

Il backend valida i dati, genera l'hash della password tramite Argon2 e crea l'utente.

**Schema:** `UtenteCreate`

Esempio di richiesta:

```json
{
    "nome": "Mario Rossi",
    "email": "mario@example.com",
    "password": "Password123"
}
```

**Risposta:** `201 Created`

Restituisce `UtenteResponse`.

**Errori principali:**

- `409 Conflict`: indirizzo email già registrato.
- `422 Unprocessable Entity`: dati non validi.

La registrazione non restituisce automaticamente i token. Per autenticarsi è necessario utilizzare il login.

### 4.4 Authentication – Login

**Metodo:** POST  
**Percorso:** `/api/auth/login`  
**Autenticazione:** non richiesta.

Verifica email e password. Se le credenziali sono corrette, crea una nuova sessione e restituisce entrambi i token.

**Schema:** `LoginRequest`

Esempio di richiesta:

```json
{
    "email": "mario@example.com",
    "password": "Password123"
}
```

**Risposta:** `200 OK`

```json
{
    "access_token": "<access_token>",
    "refresh_token": "<refresh_token>",
    "token_type": "bearer"
}
```

**Errori principali:**

- `401 Unauthorized`: email inesistente o password errata.
- `422 Unprocessable Entity`: dati non validi.

### 4.5 Authentication – Rinnovo dei token

**Metodo:** POST  
**Percorso:** `/api/auth/refresh`  
**Autenticazione:** non richiede un access token Bearer. Richiede un refresh token valido nel corpo della richiesta.

**Schema:** `RefreshRequest`

Esempio:

```json
{
    "refresh_token": "<refresh_token>"
}
```

**Risposta:** `200 OK`

```json
{
    "access_token": "<nuovo_access_token>",
    "refresh_token": "<nuovo_refresh_token>",
    "token_type": "bearer"
}
```

Il backend verifica la sessione e ruota il refresh token.

**Errori principali:**

- `401 Unauthorized`: refresh token inesistente, scaduto o revocato.
- `422 Unprocessable Entity`: richiesta non valida.

### 4.6 Authentication – Logout

**Metodo:** POST  
**Percorso:** `/api/auth/logout`  
**Autenticazione:** non richiede un access token Bearer. Richiede il refresh token nel corpo.

**Schema:** `RefreshRequest`

Esempio:

```json
{
    "refresh_token": "<refresh_token>"
}
```

**Risposta:** `204 No Content`

La sessione associata viene revocata. Il client deve eliminare localmente i token.

Un access token già emesso rimane valido fino alla propria scadenza.

### 4.7 Authentication – Profilo utente

**Metodo:** GET  
**Percorso:** `/api/auth/me`  
**Autenticazione:** obbligatoria.

Restituisce i dati dell'utente associato all'access token.

**Risposta:** `200 OK`

Restituisce `UtenteResponse`.

**Errori principali:**

- `401 Unauthorized`: token mancante, non valido o scaduto.

La risposta non contiene la password né il relativo hash.

## 5. Veicoli

Router: `app/api/routers/veicoli.py`  
Service: `app/services/veicolo_service.py`  
Repository: `app/repositories/veicolo_repository.py`

Tutti gli endpoint richiedono autenticazione tramite Bearer Token.

### 5.1 GET – Elenco dei veicoli accessibili

**Percorso:** `GET /api/veicoli`

Restituisce i veicoli:

- Di proprietà dell'utente autenticato.
- Condivisi con l'utente tramite una condivisione nello stato `ATTIVA`, con ruolo `COLLABORATORE` oppure `LETTORE`.

I veicoli non accessibili non vengono restituiti.

**Risposta:** `200 OK`

Restituisce una lista di oggetti `VeicoloResponse`, comprendenti le relative alimentazioni.

### 5.2 GET – Dettaglio di un veicolo

**Percorso:** `GET /api/veicoli/{veicolo_id}`

Restituisce i dati del veicolo identificato da `veicolo_id`, comprese le alimentazioni associate.

L'accesso è consentito:

- Al proprietario del veicolo.
- Ai collaboratori con condivisione attiva.
- Ai lettori con condivisione attiva.

**Risposta:** `200 OK`

Restituisce `VeicoloResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `404 Not Found`: veicolo inesistente o non accessibile.

### 5.3 POST – Creazione di un veicolo

**Percorso:** `POST /api/veicoli`

Crea un nuovo veicolo associato all'utente autenticato.

**Schema:** `VeicoloCreate`

Esempio di richiesta:

```json
{
    "nome_personalizzato": "La mia auto",
    "marca": "Fiat",
    "modello": "Panda",
    "targa": null,
    "anno": 2022,
    "chilometraggio": 35000,
    "alimentazioni": [1]
}
```

Il campo `alimentazioni` contiene gli identificativi delle tipologie di alimentazione associate al veicolo.

Il proprietario viene determinato dal backend attraverso l'utente autenticato e non viene ricevuto dal client.

Il backend verifica che:

- I campi obbligatori siano validi.
- Sia presente almeno un'alimentazione.
- Gli identificativi delle alimentazioni esistano.
- Non siano presenti identificativi duplicati.

**Risposta:** `201 Created`

Restituisce `VeicoloResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `404 Not Found`: una o più alimentazioni non esistono.
- `422 Unprocessable Entity`: dati non validi, alimentazioni duplicate o campi obbligatori non validi.

### 5.4 PATCH – Modifica di un veicolo

**Percorso:** `PATCH /api/veicoli/{veicolo_id}`

Modifica parzialmente i dati di un veicolo.

**Schema:** `VeicoloUpdate`

I campi non specificati mantengono il valore precedente.

Il backend verifica che il richiedente sia proprietario del veicolo. Collaboratori e lettori non possono modificarne i dati anagrafici.

Se viene specificato `alimentazioni`, l'elenco precedente viene sostituito con quello ricevuto. Deve essere presente almeno un identificativo valido.

**Risposta:** `200 OK`

Restituisce `VeicoloResponse` aggiornato.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: utente autenticato che non è proprietario.
- `404 Not Found`: veicolo inesistente o non accessibile, oppure alimentazione inesistente.
- `422 Unprocessable Entity`: richiesta vuota, campi obbligatori impostati a NULL, alimentazioni duplicate o dati non validi.

### 5.5 DELETE – Eliminazione di un veicolo

**Percorso:** `DELETE /api/veicoli/{veicolo_id}`

Elimina il veicolo.

L'operazione è consentita esclusivamente al proprietario.

Per effetto delle regole di integrità referenziale, l'eliminazione del veicolo comporta anche l'eliminazione dei dati dipendenti previsti dal modello, tra cui rifornimenti, spese, manutenzioni, promemoria, condivisioni e associazioni alle alimentazioni.

**Risposta:** `204 No Content`

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: utente autenticato che non è proprietario.
- `404 Not Found`: veicolo inesistente o non accessibile.

## 6. Condivisioni

Router: `app/api/routers/condivisioni.py`  
Service: `app/services/condivisione_service.py`  
Repository: `app/repositories/condivisione_repository.py`

Tutti gli endpoint richiedono autenticazione tramite Bearer Token.

Il modulo permette al proprietario di un veicolo di invitare altri utenti a condividere l'accesso al veicolo.

Il sistema prevede attualmente due ruoli:

- `COLLABORATORE`: può consultare il veicolo e i relativi record, creare nuovi record e modificare o eliminare esclusivamente quelli da lui creati.
- `LETTORE`: può consultare il veicolo e tutti i relativi record, senza poter creare, modificare o eliminare dati.

Il proprietario può consultare e gestire tutti i dati del veicolo, indipendentemente dall'autore dei record.

Il proprietario del veicolo è identificato dal campo `proprietario_id` dell'entità Veicolo e non è registrato come una condivisione.

### 6.1 Modello di risposta

Gli endpoint che restituiscono una condivisione utilizzano lo schema `CondivisioneResponse`.

| Campo | Tipo | Descrizione |
|---|---|---|
| `id_condivisione` | integer | Identificativo della condivisione |
| `utente_id` | integer | Identificativo dell'utente destinatario |
| `veicolo_id` | integer | Identificativo del veicolo |
| `ruolo` | string | Ruolo assegnato: `COLLABORATORE` o `LETTORE` |
| `stato` | string | Stato della condivisione |
| `data_invito` | datetime | Data e ora di creazione dell'invito |
| `data_inizio` | datetime o null | Data e ora di attivazione |
| `data_fine` | datetime o null | Data e ora di revoca |

Gli stati previsti sono:

| Stato | Descrizione |
|---|---|
| `IN_ATTESA` | Invito inviato, in attesa di accettazione |
| `ATTIVA` | Condivisione attiva |
| `REVOCATA` | Condivisione revocata |

### 6.2 GET – Elenco delle condivisioni di un veicolo

**Percorso:** `GET /api/veicoli/{veicolo_id}/condivisioni`

Restituisce le condivisioni associate al veicolo.

**Parametri del percorso:**

| Parametro | Tipo | Descrizione |
|---|---|---|
| `veicolo_id` | integer | Identificativo del veicolo |

**Autorizzazioni:** operazione riservata al proprietario del veicolo.

**Risposta:** `200 OK`

Restituisce una lista di oggetti `CondivisioneResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: utente autenticato che non è proprietario.
- `404 Not Found`: veicolo inesistente.

### 6.3 POST – Invio di un invito

**Percorso:** `POST /api/veicoli/{veicolo_id}/condivisioni`

Invia un invito a un utente per condividere il veicolo.

**Parametri del percorso:**

| Parametro | Tipo | Descrizione |
|---|---|---|
| `veicolo_id` | integer | Identificativo del veicolo |

**Schema:** `CondivisioneCreate`

**Corpo della richiesta:**

| Campo | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `email` | string | Sì | Indirizzo email dell'utente da invitare |
| `ruolo` | string | No | Ruolo da assegnare: `COLLABORATORE` o `LETTORE`. Valore predefinito: `COLLABORATORE` |

Esempio di richiesta con ruolo predefinito:

```json
{
    "email": "utente@example.com"
}
```

Esempio di richiesta con ruolo specificato:

```json
{
    "email": "utente@example.com",
    "ruolo": "LETTORE"
}
```

Il campo `ruolo` accetta esclusivamente i valori `COLLABORATORE` e `LETTORE`. Se non viene specificato, il backend assegna automaticamente `COLLABORATORE`.

Il backend individua il destinatario attraverso l'indirizzo email.

L'invito viene inizialmente creato con:

- `ruolo`: quello ricevuto nella richiesta, oppure `COLLABORATORE` se non specificato.
- `stato = IN_ATTESA`.
- `data_invito` valorizzata.
- `data_inizio = NULL`.
- `data_fine = NULL`.

**Autorizzazioni:** operazione riservata al proprietario del veicolo.

**Risposta:** `201 Created`

Restituisce l'oggetto `CondivisioneResponse` relativo all'invito creato.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: utente autenticato che non è proprietario.
- `404 Not Found`: veicolo o utente destinatario non trovato.
- `409 Conflict`: esiste già una condivisione non scaduta per la stessa coppia utente-veicolo.
- `422 Unprocessable Entity`: email o ruolo non validi oppure tentativo di invitare sé stessi.

### 6.4 GET – Elenco delle condivisioni ricevute

**Percorso:** `GET /api/condivisioni/ricevute`

Restituisce le condivisioni associate all'utente autenticato come destinatario.

Non richiede parametri.

**Risposta:** `200 OK`

Restituisce una lista di oggetti `CondivisioneResponse`.

Le registrazioni scadute vengono eliminate durante la consultazione.

### 6.5 POST – Accettazione di un invito

**Percorso:** `POST /api/condivisioni/{condivisione_id}/accetta`

Accetta un invito ricevuto.

**Parametri del percorso:**

| Parametro | Tipo | Descrizione |
|---|---|---|
| `condivisione_id` | integer | Identificativo della condivisione |

Non richiede un corpo della richiesta.

L'operazione può essere eseguita esclusivamente dall'utente destinatario dell'invito.

Dopo l'accettazione:

- `stato` diventa `ATTIVA`.
- `data_inizio` viene valorizzata con la data e l'ora correnti.
- `data_fine` rimane `NULL`.

**Risposta:** `200 OK`

Restituisce l'oggetto `CondivisioneResponse` aggiornato.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `404 Not Found`: condivisione inesistente, non appartenente all'utente autenticato oppure invito scaduto.
- `409 Conflict`: condivisione in uno stato non compatibile con l'accettazione.

### 6.6 DELETE – Annullamento di un invito

**Percorso:** `DELETE /api/condivisioni/{condivisione_id}/invito`

Annulla un invito ancora in attesa.

**Parametri del percorso:**

| Parametro | Tipo | Descrizione |
|---|---|---|
| `condivisione_id` | integer | Identificativo della condivisione |

Non richiede un corpo della richiesta.

L'operazione è riservata al proprietario del veicolo e può essere eseguita soltanto su una condivisione nello stato `IN_ATTESA`.

L'annullamento elimina la registrazione dell'invito.

**Risposta:** `204 No Content`

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: utente autenticato che non è proprietario.
- `404 Not Found`: condivisione inesistente.
- `409 Conflict`: condivisione in uno stato diverso da `IN_ATTESA`.

### 6.7 POST – Revoca di una condivisione

**Percorso:** `POST /api/condivisioni/{condivisione_id}/revoca`

Revoca una condivisione attualmente attiva.

**Parametri del percorso:**

| Parametro | Tipo | Descrizione |
|---|---|---|
| `condivisione_id` | integer | Identificativo della condivisione |

Non richiede un corpo della richiesta.

L'operazione è riservata al proprietario del veicolo.

Dopo la revoca:

- `stato` diventa `REVOCATA`.
- `data_fine` viene valorizzata con la data e l'ora correnti.

**Risposta:** `200 OK`

Restituisce l'oggetto `CondivisioneResponse` aggiornato.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: utente autenticato che non è proprietario.
- `404 Not Found`: condivisione inesistente.
- `409 Conflict`: condivisione in uno stato diverso da `ATTIVA`.

### 6.8 POST – Ripristino di una condivisione

**Percorso:** `POST /api/condivisioni/{condivisione_id}/ripristina`

Ripristina una condivisione precedentemente revocata, purché non sia trascorso il periodo massimo previsto per il ripristino.

**Parametri del percorso:**

| Parametro | Tipo | Descrizione |
|---|---|---|
| `condivisione_id` | integer | Identificativo della condivisione |

Non richiede un corpo della richiesta.

L'operazione è riservata al proprietario del veicolo.

Il ripristino riattiva la condivisione esistente, senza creare un nuovo invito.

Dopo il ripristino:

- `stato` diventa `ATTIVA`.
- `data_inizio` viene aggiornata con la data e l'ora correnti.
- `data_fine` viene impostata a `NULL`.
- `data_invito` rimane invariata.

**Risposta:** `200 OK`

Restituisce l'oggetto `CondivisioneResponse` aggiornato.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: utente autenticato che non è proprietario.
- `404 Not Found`: condivisione inesistente oppure periodo di ripristino scaduto.
- `409 Conflict`: condivisione in uno stato diverso da `REVOCATA`.

### 6.9 Scadenza degli inviti e delle condivisioni revocate

Il backend applica una gestione temporale delle condivisioni.

| Situazione | Comportamento |
|---|---|
| Invito in attesa da 30 giorni | L'invito scade e la relativa registrazione viene eliminata |
| Condivisione revocata da non più di 30 giorni | Il proprietario può ripristinarla |
| Condivisione revocata da più di 30 giorni | La registrazione viene eliminata e non può essere ripristinata |

La pulizia delle registrazioni scadute viene effettuata durante le operazioni di gestione e consultazione delle condivisioni.

La revoca o l'eliminazione di una condivisione non comporta l'eliminazione dei rifornimenti, delle spese o degli altri dati storici associati al veicolo.

## 7. Rifornimenti

Router: `app/api/routers/rifornimenti.py`  
Service: `app/services/rifornimento_service.py`

Tutti gli endpoint richiedono autenticazione tramite Bearer Token.

La stessa entità gestisce rifornimenti tradizionali e ricariche elettriche.

### 7.1 GET – Elenco rifornimenti

**Percorso:** `GET /api/veicoli/{veicolo_id}/rifornimenti`

Restituisce i rifornimenti associati al veicolo, ordinati per data e ora decrescente.

L'accesso è consentito:

- Al proprietario del veicolo.
- Ai collaboratori con condivisione attiva.
- Ai lettori con condivisione attiva.

Tutti e tre possono consultare i rifornimenti indipendentemente dall'autore.

**Risposta:** `200 OK`

Restituisce una lista di `RifornimentoResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `404 Not Found`: veicolo inesistente o non accessibile.

### 7.2 POST – Creazione rifornimento

**Percorso:** `POST /api/veicoli/{veicolo_id}/rifornimenti`

**Schema:** `RifornimentoCreate`

Crea un nuovo rifornimento o una nuova ricarica.

L'operazione è consentita al proprietario e ai collaboratori. I lettori possono soltanto consultare i dati e non possono creare rifornimenti.

Il backend:

- Verifica il permesso di scrittura sul veicolo.
- Verifica l'esistenza dell'alimentazione.
- Verifica che l'alimentazione sia associata al veicolo.
- Verifica la coerenza tra alimentazione, quantità e tipo di ricarica.
- Determina automaticamente l'autore e l'unità di misura.
- Calcola il prezzo unitario quando possibile.

**Risposta:** `201 Created`

Restituisce `RifornimentoResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: utente con ruolo `LETTORE` che tenta di creare un rifornimento.
- `404 Not Found`: veicolo o alimentazione inesistente, oppure veicolo non accessibile.
- `400 Bad Request`: alimentazione esistente ma non associata al veicolo.
- `422 Unprocessable Entity`: dati non validi o regole applicative non rispettate.

### 7.3 PATCH – Modifica rifornimento

**Percorso:** `PATCH /api/veicoli/{veicolo_id}/rifornimenti/{rifornimento_id}`

**Schema:** `RifornimentoUpdate`

Modifica parzialmente un rifornimento esistente.

Il backend verifica l'accesso al veicolo, l'appartenenza del rifornimento e i permessi dell'utente.

È possibile trasferire un rifornimento a un altro veicolo tramite `veicolo_id`, purché l'utente abbia i permessi necessari sia sul veicolo di origine sia su quello di destinazione e l'alimentazione sia associata al veicolo di destinazione.

**Permessi:**

- Proprietario: può modificare tutti i rifornimenti del veicolo.
- Collaboratore: può modificare esclusivamente i propri rifornimenti.
- Lettore: non può modificare rifornimenti.

**Risposta:** `200 OK`

Restituisce `RifornimentoResponse` aggiornato.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di modificare un rifornimento oppure collaboratore che tenta di modificare un rifornimento non proprio.
- `404 Not Found`: veicolo, rifornimento o alimentazione inesistente oppure non accessibile.
- `400 Bad Request`: alimentazione non associata al veicolo di destinazione.
- `422 Unprocessable Entity`: dati non validi o regole applicative non rispettate.

### 7.4 DELETE – Eliminazione rifornimento

**Percorso:** `DELETE /api/veicoli/{veicolo_id}/rifornimenti/{rifornimento_id}`

Elimina definitivamente il rifornimento.

**Permessi:**

- Proprietario: può eliminare qualsiasi rifornimento del veicolo.
- Collaboratore: può eliminare esclusivamente i propri rifornimenti.
- Lettore: non può eliminare rifornimenti.

**Risposta:** `204 No Content`

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di eliminare un rifornimento oppure collaboratore che tenta di eliminare un rifornimento non proprio.
- `404 Not Found`: veicolo o rifornimento inesistente oppure non accessibile.

## 8. Categorie di spesa

Router: `app/api/routers/categorie_spesa.py`  
Service: `app/services/categoria_spesa_service.py`  
Repository: `app/repositories/categoria_spesa_repository.py`

Tutti gli endpoint richiedono autenticazione tramite Bearer Token.

Le categorie possono essere:

- **Predefinite:** appartengono al sistema e hanno `utente_id = NULL`.
- **Personalizzate:** appartengono all'utente che le ha create.

Le categorie personalizzate sono associate al singolo utente e non vengono condivise automaticamente con gli altri utenti che hanno accesso allo stesso veicolo.

### 8.1 GET – Elenco categorie

**Percorso:** `GET /api/categorie-spesa`

Restituisce le categorie predefinite e quelle personali dell'utente autenticato.

Le categorie personalizzate degli altri utenti non vengono restituite.

**Risposta:** `200 OK`

Restituisce una lista di `CategoriaSpesaResponse`.

### 8.2 POST – Creazione categoria

**Percorso:** `POST /api/categorie-spesa`

**Schema:** `CategoriaSpesaCreate`

Crea una categoria principale o una sottocategoria personale.

Esempio:

```json
{
    "nome": "Manutenzione",
    "descrizione": "Spese di manutenzione del veicolo",
    "categoria_padre_id": null
}
```

Per creare una sottocategoria è necessario specificare `categoria_padre_id`.

Il backend determina automaticamente `utente_id` in base all'utente autenticato.

Il service verifica:

- L'esistenza della categoria padre, se specificata.
- La proprietà della categoria padre.
- Il rispetto della gerarchia massima di due livelli.
- L'unicità del nome nello stesso ambito.
- La validità dei dati.

**Risposta:** `201 Created`

Restituisce `CategoriaSpesaResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: tentativo di utilizzare una categoria personalizzata appartenente a un altro utente.
- `404 Not Found`: categoria padre inesistente.
- `409 Conflict`: nome già utilizzato nello stesso ambito.
- `422 Unprocessable Entity`: dati non validi o gerarchia non consentita.

## 9. Spese

Router: `app/api/routers/spese.py`  
Service: `app/services/spesa_service.py`  
Repository: `app/repositories/spesa_repository.py`

Tutti gli endpoint richiedono autenticazione tramite Bearer Token.

### 9.1 GET – Elenco spese

**Percorso:** `GET /api/veicoli/{veicolo_id}/spese`

Restituisce tutte le spese associate al veicolo.

L'accesso è consentito al proprietario, ai collaboratori e ai lettori con condivisione attiva.

Tutti possono consultare le spese indipendentemente dall'autore.

**Risposta:** `200 OK`

Restituisce una lista di `SpesaResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `404 Not Found`: veicolo inesistente o non accessibile.

### 9.2 POST – Creazione spesa

**Percorso:** `POST /api/veicoli/{veicolo_id}/spese`

**Schema:** `SpesaCreate`

Esempio:

```json
{
    "categoria_id": 1,
    "importo": 75.50,
    "data_spesa": "2026-12-20",
    "descrizione": "Cambio olio"
}
```

Il veicolo e l'utente autore vengono determinati dal backend.

L'operazione è consentita al proprietario e ai collaboratori. I lettori non possono creare spese.

La categoria deve essere predefinita oppure personalizzata e appartenente all'utente autenticato.

**Risposta:** `201 Created`

Restituisce `SpesaResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di creare una spesa oppure categoria personalizzata appartenente a un altro utente.
- `404 Not Found`: veicolo non accessibile o categoria inesistente.
- `422 Unprocessable Entity`: dati non validi.

### 9.3 PATCH – Modifica spesa

**Percorso:** `PATCH /api/veicoli/{veicolo_id}/spese/{spesa_id}`

**Schema:** `SpesaUpdate`

Modifica parzialmente una spesa. I campi omessi mantengono il valore precedente.

**Permessi:**

- Proprietario: può modificare tutte le spese del veicolo.
- Collaboratore: può modificare esclusivamente le proprie spese.
- Lettore: non può modificare spese.

La categoria eventualmente specificata deve essere utilizzabile dall'utente.

**Risposta:** `200 OK`

Restituisce `SpesaResponse` aggiornata.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di modificare una spesa, collaboratore che tenta di modificare una spesa non propria oppure categoria non autorizzata.
- `404 Not Found`: veicolo, spesa o categoria inesistente oppure non accessibile.
- `422 Unprocessable Entity`: dati non validi.

### 9.4 DELETE – Eliminazione spesa

**Percorso:** `DELETE /api/veicoli/{veicolo_id}/spese/{spesa_id}`

Elimina definitivamente una spesa.

**Permessi:**

- Proprietario: può eliminare tutte le spese del veicolo.
- Collaboratore: può eliminare esclusivamente le proprie spese.
- Lettore: non può eliminare spese.

**Risposta:** `204 No Content`

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di eliminare una spesa oppure collaboratore che tenta di eliminare una spesa non propria.
- `404 Not Found`: veicolo o spesa inesistente oppure non accessibile.

## 10. Manutenzioni

Router: `app/api/routers/manutenzioni.py`  
Service: `app/services/manutenzione_service.py`  
Repository: `app/repositories/manutenzione_repository.py`

Tutti gli endpoint richiedono autenticazione tramite Bearer Token.

Il modulo permette di registrare gli interventi di manutenzione già effettuati su un veicolo.

La manutenzione è distinta dal promemoria: le eventuali scadenze associate a un intervento non generano automaticamente nuovi promemoria.

### 10.1 Modello dei dati

Gli endpoint utilizzano gli schemi `ManutenzioneCreate`, `ManutenzioneUpdate` e `ManutenzioneResponse`.

| Campo | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `id_manutenzione` | integer | Generato | Identificativo della manutenzione |
| `veicolo_id` | integer | Generato | Identificativo del veicolo associato |
| `utente_id` | integer | Generato | Identificativo dell'autore |
| `tipo` | string | Sì | Tipologia dell'intervento, massimo 100 caratteri |
| `descrizione` | string | Sì | Descrizione dell'intervento |
| `data_intervento` | date | Sì | Data dell'intervento |
| `chilometraggio` | integer o null | No | Chilometraggio al momento dell'intervento |
| `costo` | decimal o null | No | Costo dell'intervento |
| `prossima_scadenza` | date o null | No | Data della prossima scadenza |
| `prossimo_chilometraggio` | integer o null | No | Chilometraggio previsto per il prossimo intervento |

Il campo `utente_id` viene determinato automaticamente dal backend in base all'utente autenticato. Il client non deve inviarlo.

Il campo `veicolo_id` viene determinato attraverso il parametro del percorso.

### 10.2 POST – Creazione manutenzione

**Percorso:** `POST /api/veicoli/{veicolo_id}/manutenzioni`

**Schema:** `ManutenzioneCreate`

Crea una nuova registrazione di manutenzione per il veicolo indicato.

L'operazione è consentita al proprietario e ai collaboratori. I lettori possono soltanto consultare le manutenzioni.

Esempio:

```json
{
    "tipo": "Tagliando",
    "descrizione": "Sostituzione olio motore e filtri",
    "data_intervento": "2026-12-20",
    "chilometraggio": 45000,
    "costo": "180.00",
    "prossima_scadenza": "2027-12-20",
    "prossimo_chilometraggio": 60000
}
```

I campi `chilometraggio`, `costo`, `prossima_scadenza` e `prossimo_chilometraggio` sono facoltativi.

Le due scadenze possono essere valorizzate indipendentemente, entrambe oppure nessuna delle due.

Il backend:

- Verifica che il veicolo esista e sia accessibile all'utente.
- Verifica che l'utente disponga del permesso di scrittura.
- Determina automaticamente l'autore della manutenzione.
- Rimuove gli spazi iniziali e finali dai campi testuali.
- Verifica che `tipo` e `descrizione` non siano vuoti.
- Verifica che il chilometraggio e il costo, quando specificati, non siano negativi.

**Risposta:** `201 Created`

Restituisce `ManutenzioneResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di creare una manutenzione.
- `404 Not Found`: veicolo inesistente o non accessibile.
- `422 Unprocessable Entity`: dati non validi, campi obbligatori mancanti o valori numerici negativi.

### 10.3 GET – Elenco manutenzioni

**Percorso:** `GET /api/veicoli/{veicolo_id}/manutenzioni`

Restituisce tutte le manutenzioni associate al veicolo.

Le manutenzioni sono ordinate per data dell'intervento decrescente. A parità di data viene utilizzato l'identificativo della manutenzione come criterio secondario.

Il proprietario, i collaboratori e i lettori con condivisione attiva possono consultare tutte le manutenzioni del veicolo, indipendentemente dall'autore.

**Risposta:** `200 OK`

Restituisce una lista di oggetti `ManutenzioneResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `404 Not Found`: veicolo inesistente o non accessibile.

### 10.4 PATCH – Modifica manutenzione

**Percorso:** `PATCH /api/veicoli/{veicolo_id}/manutenzioni/{manutenzione_id}`

**Schema:** `ManutenzioneUpdate`

Modifica parzialmente una manutenzione esistente.

I campi non specificati mantengono il valore precedente.

I campi `tipo`, `descrizione` e `data_intervento` non possono essere impostati a `NULL` quando vengono specificati nella richiesta.

I campi facoltativi possono essere impostati a `NULL` per rimuovere il valore precedentemente memorizzato.

**Permessi:**

- Proprietario: può modificare tutte le manutenzioni del veicolo.
- Collaboratore: può modificare esclusivamente le manutenzioni da lui create.
- Lettore: non può modificare manutenzioni.

Il backend verifica che la manutenzione appartenga al veicolo indicato nel percorso.

**Risposta:** `200 OK`

Restituisce `ManutenzioneResponse` aggiornata.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di modificare una manutenzione oppure collaboratore che tenta di modificare una manutenzione non propria.
- `404 Not Found`: veicolo o manutenzione inesistente oppure non accessibile.
- `422 Unprocessable Entity`: richiesta vuota, campi obbligatori impostati a `NULL` o dati non validi.

### 10.5 DELETE – Eliminazione manutenzione

**Percorso:** `DELETE /api/veicoli/{veicolo_id}/manutenzioni/{manutenzione_id}`

Elimina definitivamente una manutenzione.

Il backend verifica che la manutenzione appartenga al veicolo indicato nel percorso.

**Permessi:**

- Proprietario: può eliminare qualsiasi manutenzione del veicolo.
- Collaboratore: può eliminare esclusivamente le manutenzioni da lui create.
- Lettore: non può eliminare manutenzioni.

**Risposta:** `204 No Content`

La risposta non contiene un corpo.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di eliminare una manutenzione oppure collaboratore che tenta di eliminare una manutenzione non propria.
- `404 Not Found`: veicolo o manutenzione inesistente oppure non accessibile.

### 10.6 Relazione con i promemoria

La registrazione di una manutenzione descrive un intervento già effettuato.

I campi `prossima_scadenza` e `prossimo_chilometraggio` permettono di memorizzare le informazioni relative al successivo intervento previsto.

Questi valori non generano automaticamente record nella tabella `promemoria`.

La creazione e la gestione dei promemoria rimangono operazioni separate, esposte dagli endpoint del relativo modulo.

## 11. Promemoria

Router: `app/api/routers/promemoria.py`  
Service: `app/services/promemoria_service.py`  
Repository: `app/repositories/promemoria_repository.py`

Tutti gli endpoint richiedono autenticazione tramite Bearer Token.

Il modulo permette di gestire promemoria associati ai veicoli, utilizzabili per tenere traccia di scadenze temporali o chilometriche.

Un promemoria può avere una scadenza basata sulla data, sul chilometraggio oppure su entrambi i criteri.

La gestione dei promemoria è indipendente dalla registrazione degli interventi di manutenzione.

### 11.1 Modello dei dati

Gli endpoint utilizzano gli schemi `PromemoriaCreate`, `PromemoriaUpdate` e `PromemoriaResponse`.

| Campo | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `id_promemoria` | integer | Generato | Identificativo del promemoria |
| `veicolo_id` | integer | Generato | Identificativo del veicolo associato |
| `utente_id` | integer | Generato | Identificativo dell'autore |
| `titolo` | string | Sì | Titolo del promemoria, massimo 150 caratteri |
| `descrizione` | string o null | No | Descrizione aggiuntiva |
| `data_scadenza` | date o null | No | Data entro cui effettuare l'attività |
| `chilometraggio_scadenza` | integer o null | No | Chilometraggio al quale effettuare l'attività |
| `stato` | string | Sì | Stato corrente del promemoria |

Il campo `utente_id` viene determinato automaticamente dal backend in base all'utente autenticato. Il client non deve inviarlo.

Il campo `veicolo_id` viene determinato attraverso il parametro del percorso.

Lo stato iniziale viene impostato automaticamente dal modello ORM a `ATTIVO`.

Gli stati ammessi sono:

| Stato | Descrizione |
|---|---|
| `ATTIVO` | Promemoria ancora da completare |
| `COMPLETATO` | Attività completata |
| `ARCHIVIATO` | Promemoria archiviato |

Il valore `ATTIVA` non è uno stato valido per i promemoria: è utilizzato esclusivamente per le condivisioni.

### 11.2 Regole di validazione

Il backend applica le seguenti regole:

- Il titolo è obbligatorio e non può superare 150 caratteri.
- Il titolo viene normalizzato rimuovendo gli spazi iniziali e finali; un titolo composto esclusivamente da spazi non è valido.
- La descrizione è facoltativa. Una descrizione composta esclusivamente da spazi viene normalizzata a `NULL`.
- Deve essere specificata almeno una scadenza tra `data_scadenza` e `chilometraggio_scadenza`.
- Il chilometraggio di scadenza, quando specificato, non può essere negativo.
- Lo stato deve essere uno tra `ATTIVO`, `COMPLETATO` e `ARCHIVIATO`.

Durante una modifica, i campi non specificati mantengono il valore precedente.

È possibile rimuovere una delle due scadenze soltanto se l'altra rimane valorizzata. Non è possibile eliminare entrambe le scadenze lasciando il promemoria senza alcun criterio di scadenza.

### 11.3 POST – Creazione promemoria

**Percorso:** `POST /api/veicoli/{veicolo_id}/promemoria`

**Schema:** `PromemoriaCreate`

Crea un nuovo promemoria associato al veicolo indicato.

L'operazione è consentita al proprietario e ai collaboratori. I lettori possono soltanto consultare i promemoria.

Esempio di richiesta:

```json
{
    "titolo": "Rinnovo assicurazione",
    "descrizione": "Verificare il rinnovo della polizza",
    "data_scadenza": "2027-01-31",
    "chilometraggio_scadenza": null
}
```

È possibile creare un promemoria basato esclusivamente sul chilometraggio:

```json
{
    "titolo": "Controllo pneumatici",
    "descrizione": "Verificare lo stato degli pneumatici",
    "data_scadenza": null,
    "chilometraggio_scadenza": 50000
}
```

Il backend:

- Verifica che il veicolo esista e sia accessibile all'utente.
- Verifica che l'utente disponga del permesso di scrittura.
- Determina automaticamente l'autore del promemoria.
- Normalizza titolo e descrizione.
- Verifica che sia presente almeno una scadenza.
- Verifica che il chilometraggio non sia negativo, quando specificato.
- Imposta automaticamente lo stato iniziale a `ATTIVO`.

**Risposta:** `201 Created`

Restituisce `PromemoriaResponse`.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di creare un promemoria.
- `404 Not Found`: veicolo inesistente o non accessibile.
- `422 Unprocessable Entity`: dati non validi, titolo mancante o non valido, assenza di scadenze oppure chilometraggio negativo.

### 11.4 GET – Elenco promemoria

**Percorso:** `GET /api/veicoli/{veicolo_id}/promemoria`

Restituisce tutti i promemoria associati al veicolo.

I risultati vengono ordinati dal repository utilizzando la data di scadenza, il chilometraggio di scadenza e l'identificativo del promemoria come criteri successivi.

Il proprietario, i collaboratori e i lettori con condivisione attiva possono consultare tutti i promemoria del veicolo, indipendentemente dall'autore.

**Risposta:** `200 OK`

Restituisce una lista di oggetti `PromemoriaResponse`.

La risposta è una lista anche quando è presente un solo promemoria o nessun promemoria.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `404 Not Found`: veicolo inesistente o non accessibile.

### 11.5 PATCH – Modifica promemoria

**Percorso:** `PATCH /api/veicoli/{veicolo_id}/promemoria/{promemoria_id}`

**Schema:** `PromemoriaUpdate`

Modifica parzialmente un promemoria esistente.

I campi non specificati mantengono il valore precedente.

Il titolo, quando specificato, non può essere impostato a `NULL` e non può essere composto esclusivamente da spazi.

La descrizione e le singole scadenze possono essere impostate a `NULL`, rispettando la regola secondo cui deve rimanere almeno una scadenza valorizzata.

Lo stato può essere modificato esclusivamente utilizzando uno dei valori ammessi: `ATTIVO`, `COMPLETATO` o `ARCHIVIATO`.

**Permessi:**

- Proprietario: può modificare tutti i promemoria del veicolo.
- Collaboratore: può modificare esclusivamente i promemoria da lui creati.
- Lettore: non può modificare promemoria.

Il backend verifica che il promemoria appartenga al veicolo indicato nel percorso.

**Risposta:** `200 OK`

Restituisce `PromemoriaResponse` aggiornato.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di modificare un promemoria oppure collaboratore che tenta di modificare un promemoria non proprio.
- `404 Not Found`: veicolo o promemoria inesistente oppure non accessibile.
- `422 Unprocessable Entity`: richiesta vuota, titolo non valido, stato non ammesso, chilometraggio negativo oppure rimozione di entrambe le scadenze.

### 11.6 DELETE – Eliminazione promemoria

**Percorso:** `DELETE /api/veicoli/{veicolo_id}/promemoria/{promemoria_id}`

Elimina definitivamente un promemoria.

Il backend verifica che il promemoria appartenga al veicolo indicato nel percorso.

**Permessi:**

- Proprietario: può eliminare qualsiasi promemoria del veicolo.
- Collaboratore: può eliminare esclusivamente i promemoria da lui creati.
- Lettore: non può eliminare promemoria.

**Risposta:** `204 No Content`

La risposta non contiene un corpo.

**Errori principali:**

- `401 Unauthorized`: autenticazione non valida.
- `403 Forbidden`: lettore che tenta di eliminare un promemoria oppure collaboratore che tenta di eliminare un promemoria non proprio.
- `404 Not Found`: veicolo o promemoria inesistente oppure non accessibile.

### 11.7 Relazione con le manutenzioni

La manutenzione registra un intervento già effettuato e può contenere informazioni sulle scadenze del successivo intervento.

Il promemoria rappresenta invece un'attività da ricordare e gestire autonomamente.

La creazione di una manutenzione non genera automaticamente un promemoria e la creazione di un promemoria non modifica le registrazioni di manutenzione.

## 12. Matrice dei permessi

Il sistema applica autorizzazioni differenti in base al ruolo dell'utente rispetto al veicolo.

Il proprietario è l'utente identificato dal campo `proprietario_id` del veicolo. I ruoli `COLLABORATORE` e `LETTORE` sono invece assegnati attraverso la relazione `Condivisione`.

| Operazione | Proprietario | Collaboratore | Lettore |
|---|---|---|---|
| Visualizzare il veicolo | Sì | Sì | Sì |
| Visualizzare rifornimenti | Sì | Sì | Sì |
| Visualizzare spese | Sì | Sì | Sì |
| Visualizzare manutenzioni | Sì | Sì | Sì |
| Visualizzare promemoria | Sì | Sì | Sì |
| Creare rifornimenti | Sì | Sì | No |
| Creare spese | Sì | Sì | No |
| Creare manutenzioni | Sì | Sì | No |
| Creare promemoria | Sì | Sì | No |
| Modificare i propri record | Sì | Sì | No |
| Eliminare i propri record | Sì | Sì | No |
| Modificare record altrui | Sì | No | No |
| Eliminare record altrui | Sì | No | No |
| Modificare i dati anagrafici del veicolo | Sì | No | No |
| Eliminare il veicolo | Sì | No | No |
| Gestire le condivisioni | Sì | No | No |

Per dati anagrafici del veicolo si intendono:

- Nome personalizzato.
- Marca.
- Modello.
- Targa.
- Anno.
- Chilometraggio.
- Alimentazioni associate.

La regola relativa ai record si applica a rifornimenti, spese, manutenzioni e promemoria.

Il collaboratore può modificare ed eliminare esclusivamente i record di cui risulta autore. Il proprietario può intervenire su tutti i record del veicolo, indipendentemente dall'autore.

Il lettore dispone esclusivamente dei permessi di consultazione.

Le autorizzazioni vengono verificate dal backend e non devono essere considerate affidabili se applicate soltanto attraverso controlli nell'interfaccia Android.

## 13. Codici di stato HTTP

Gli endpoint implementati possono utilizzare i seguenti codici:

| Codice | Significato | Utilizzo |
|---|---|---|
| `200 OK` | Richiesta completata | Consultazione, login, rinnovo token e aggiornamento |
| `201 Created` | Risorsa creata | Registrazione, creazione veicolo, invito, rifornimento, categoria, spesa, manutenzione e promemoria |
| `204 No Content` | Operazione completata senza corpo | Logout, eliminazioni e annullamento invito |
| `400 Bad Request` | Richiesta non accettabile secondo la logica applicativa | Alimentazione non associata al veicolo |
| `401 Unauthorized` | Autenticazione non valida | Token assente, non valido o scaduto; credenziali errate |
| `403 Forbidden` | Operazione non consentita | Utente autenticato senza permessi sufficienti |
| `404 Not Found` | Risorsa non trovata o non accessibile | Risorsa inesistente o accesso non disponibile secondo il service |
| `409 Conflict` | Conflitto | Email duplicata, categoria duplicata o operazione non compatibile con lo stato della condivisione |
| `422 Unprocessable Entity` | Richiesta non valida | Errori di validazione Pydantic o regole applicative |
| `503 Service Unavailable` | Servizio non disponibile | Errore durante la verifica della connessione al database |

FastAPI utilizza HTTP `422` per gli errori di validazione delle richieste. Gli errori applicativi vengono gestiti dai service attraverso le eccezioni HTTP previste.

## 14. Documentazione interattiva

FastAPI genera automaticamente la documentazione OpenAPI.

Gli indirizzi disponibili nell'ambiente locale sono:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Specifica OpenAPI: `http://127.0.0.1:8000/openapi.json`

Attraverso Swagger UI è possibile consultare gli endpoint, gli schemi, le risposte e i codici HTTP, oltre a eseguire richieste di prova.

## 15. Schemi Pydantic

Gli schemi sono organizzati nella directory:

`backend/app/schemas/`

| Entità | Schemi implementati |
|---|---|
| Utente | `UtenteCreate`, `UtenteResponse` |
| Autenticazione | `LoginRequest`, `RefreshRequest`, `TokenResponse` |
| Veicolo | `VeicoloCreate`, `VeicoloUpdate`, `VeicoloResponse` |
| Alimentazione | `AlimentazioneCreate`, `AlimentazioneResponse` |
| Condivisione | `CondivisioneCreate`, `CondivisioneResponse` |
| Rifornimento | `RifornimentoCreate`, `RifornimentoUpdate`, `RifornimentoResponse` |
| Categoria di spesa | `CategoriaSpesaCreate`, `CategoriaSpesaResponse` |
| Spesa | `SpesaCreate`, `SpesaUpdate`, `SpesaResponse` |
| Manutenzione | `ManutenzioneCreate`, `ManutenzioneUpdate`, `ManutenzioneResponse` |
| Promemoria | `PromemoriaCreate`, `PromemoriaUpdate`, `PromemoriaResponse` |

Le alimentazioni dispongono di schemi, ma non hanno ancora endpoint autonomi di gestione.

## 16. Stato dell'implementazione

| Modulo | Schemi | Repository | Service | Router/API | Test |
|---|---|---|---|---|---|
| Utente e autenticazione | Implementati | Accesso SQLAlchemy nel service | Implementato | Implementati | Implementati |
| Veicoli | Implementati | Implementato | Implementato | Implementati | Implementati |
| Alimentazioni | Implementati | Funzioni repository disponibili per il modulo Veicoli | Verifica nel service Veicoli | Endpoint autonomi non implementati | Verifiche nel modulo Veicoli |
| Condivisioni | Implementati | Implementato | Implementato | Implementati | Implementati |
| Rifornimenti | Implementati | Implementato | Implementato | Implementati | Implementati |
| Categorie di spesa | Implementati | Implementato | Implementato | Implementati | Implementati |
| Spese | Implementati | Implementato | Implementato | Implementati | Implementati |
| Manutenzioni | Implementati | Implementato | Implementato | Implementati | Implementati |
| Promemoria | Implementati | Implementato | Implementato | Implementati | Implementati |
| Statistiche | Da implementare | Da implementare | Da implementare | Da implementare | Da implementare |
| Sincronizzazione | Da progettare | Da progettare | Da progettare | Da progettare | Da progettare |

### 16.1 Elenco degli endpoint implementati

**Health**

- `GET /health`
- `GET /health/database`

**Autenticazione**

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/refresh`
- `POST /api/auth/logout`
- `GET /api/auth/me`

**Veicoli**

- `GET /api/veicoli`
- `GET /api/veicoli/{veicolo_id}`
- `POST /api/veicoli`
- `PATCH /api/veicoli/{veicolo_id}`
- `DELETE /api/veicoli/{veicolo_id}`

**Condivisioni**

- `GET /api/veicoli/{veicolo_id}/condivisioni`
- `POST /api/veicoli/{veicolo_id}/condivisioni`
- `GET /api/condivisioni/ricevute`
- `POST /api/condivisioni/{condivisione_id}/accetta`
- `DELETE /api/condivisioni/{condivisione_id}/invito`
- `POST /api/condivisioni/{condivisione_id}/revoca`
- `POST /api/condivisioni/{condivisione_id}/ripristina`

**Rifornimenti**

- `GET /api/veicoli/{veicolo_id}/rifornimenti`
- `POST /api/veicoli/{veicolo_id}/rifornimenti`
- `PATCH /api/veicoli/{veicolo_id}/rifornimenti/{rifornimento_id}`
- `DELETE /api/veicoli/{veicolo_id}/rifornimenti/{rifornimento_id}`

**Categorie di spesa**

- `GET /api/categorie-spesa`
- `POST /api/categorie-spesa`

**Spese**

- `GET /api/veicoli/{veicolo_id}/spese`
- `POST /api/veicoli/{veicolo_id}/spese`
- `PATCH /api/veicoli/{veicolo_id}/spese/{spesa_id}`
- `DELETE /api/veicoli/{veicolo_id}/spese/{spesa_id}`

**Manutenzioni**

- `GET /api/veicoli/{veicolo_id}/manutenzioni`
- `POST /api/veicoli/{veicolo_id}/manutenzioni`
- `PATCH /api/veicoli/{veicolo_id}/manutenzioni/{manutenzione_id}`
- `DELETE /api/veicoli/{veicolo_id}/manutenzioni/{manutenzione_id}`

**Promemoria**

- `GET /api/veicoli/{veicolo_id}/promemoria`
- `POST /api/veicoli/{veicolo_id}/promemoria`
- `PATCH /api/veicoli/{veicolo_id}/promemoria/{promemoria_id}`
- `DELETE /api/veicoli/{veicolo_id}/promemoria/{promemoria_id}`

### 16.2 Attività successive

Devono ancora essere progettati e realizzati:

- Gli endpoint per la consultazione delle statistiche.
- Gli endpoint necessari alla sincronizzazione dei dati con l'applicazione Android.
- Eventuali endpoint autonomi per la consultazione delle tipologie di alimentazione.

La presenza di modelli o schemi Pydantic non implica che una funzionalità sia già accessibile tramite API REST.

## 17. Sicurezza

Le richieste protette devono utilizzare access token Bearer.

Il backend deve mantenere riservati:

- Il segreto utilizzato per firmare i JWT.
- Le password degli utenti.
- I refresh token originali.
- Le credenziali di accesso al database.

Le password vengono memorizzate mediante hash Argon2. I refresh token vengono memorizzati mediante hash SHA-256.

Le variabili contenenti credenziali e segreti devono essere conservate in file non versionati e non devono essere incluse nel repository pubblico.

I controlli di autorizzazione relativi a proprietario, collaboratore e lettore devono essere eseguiti dal backend. Il client non deve poter ottenere permessi aggiuntivi modificando l'interfaccia o le richieste HTTP.

In produzione l'API deve essere esposta tramite HTTPS.

## 18. Aggiornamento del documento

La documentazione deve essere aggiornata ogni volta che vengono aggiunti, modificati o rimossi:

- Endpoint e metodi HTTP.
- Parametri delle richieste.
- Schemi Pydantic.
- Repository e service.
- Formati delle risposte.
- Codici di stato HTTP.
- Regole di validazione.
- Regole applicative e autorizzazioni.
- Comportamenti relativi alle transazioni e alla gestione degli errori.
- Meccanismi di autenticazione e gestione delle sessioni.

Gli elementi ancora in fase di progettazione devono essere identificati come tali e non descritti come funzionalità già disponibili.

**Stato del documento:** aggiornato al 24 dicembre 2026