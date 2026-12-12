# Documentazione API REST – CarbuLog

## 1. Introduzione

Il backend di CarbuLog espone un'API REST realizzata con FastAPI.

L'API consente ai client, tra cui l'applicazione Android, di comunicare con il server attraverso richieste HTTP.

Gli endpoint restituiscono risposte in formato JSON.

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

URL base dell'ambiente locale:

`http://127.0.0.1:8000`

## 3. Endpoint disponibili

Attualmente sono implementati due endpoint di controllo, entrambi appartenenti alla categoria `Health`.

### 3.1 Verifica dello stato dell'API

**Metodo:** GET

**Percorso:** `/health`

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

### 3.2 Verifica della connessione al database

**Metodo:** GET

**Percorso:** `/health/database`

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

## 4. Codici di stato HTTP

Gli endpoint attualmente implementati utilizzano i seguenti codici HTTP:

| Codice | Significato | Utilizzo |
|---|---|---|
| `200 OK` | Richiesta completata correttamente | Verifica positiva |
| `503 Service Unavailable` | Servizio non disponibile | Errore durante la verifica del database |
| `404 Not Found` | Risorsa non trovata | Percorso non registrato nell'API |

## 5. Documentazione interattiva

FastAPI genera automaticamente una documentazione interattiva basata sullo standard OpenAPI.

È disponibile all'indirizzo:

`http://127.0.0.1:8000/docs`

Attraverso Swagger UI è possibile:

- Consultare gli endpoint disponibili.
- Visualizzare i metodi HTTP.
- Leggere le descrizioni delle operazioni.
- Eseguire richieste direttamente dal browser.
- Consultare le risposte restituite dal server.

È inoltre disponibile la documentazione alternativa:

`http://127.0.0.1:8000/redoc`

## 6. Stato dell'API

Attualmente l'API contiene esclusivamente endpoint di controllo.

Non sono ancora stati implementati gli endpoint funzionali per:

- Registrazione e autenticazione degli utenti.
- Gestione dei veicoli.
- Gestione dei rifornimenti.
- Consultazione dello storico dei consumi.
- Condivisione dei veicoli.
- Sincronizzazione dei dati tra applicazione Android e backend.

Questi endpoint verranno documentati man mano che saranno sviluppati.

## 7. Aggiornamento del documento

La documentazione deve essere aggiornata ogni volta che vengono aggiunti, modificati o rimossi endpoint, parametri, schemi di richiesta, risposte o codici di stato HTTP.

**Stato del documento:** prima versione – 11 dicembre 2026.