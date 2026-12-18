# Documentazione API REST – CarbuLog

## 1. Introduzione

Il backend di CarbuLog espone un'API REST realizzata con FastAPI.

L'API consente ai client, tra cui l'applicazione Android, di comunicare con il server attraverso richieste HTTP.

Gli endpoint restituiscono risposte in formato JSON.

La validazione dei dati in ingresso e in uscita viene gestita attraverso schemi Pydantic. Le regole applicative e i controlli di autorizzazione vengono invece implementati nel livello service del backend.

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

I codici di stato relativi alle future operazioni CRUD e di autenticazione saranno documentati quando verranno implementati i rispettivi endpoint.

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

## 6. Schemi Pydantic

Gli schemi Pydantic definiscono la struttura dei dati utilizzati dal backend per validare le richieste e costruire le risposte JSON.

Gli schemi sono organizzati nella directory:

`backend/app/schemas/`

La loro implementazione costituisce la base per i futuri endpoint REST, ma non implica che tali endpoint siano già disponibili.

### 6.1 Utente

File: `app/schemas/utente.py`

#### UtenteCreate

Schema utilizzato per la registrazione di un nuovo utente.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `nome` | str | Sì | Da 1 a 100 caratteri |
| `email` | EmailStr | Sì | Indirizzo email valido |
| `password` | str | Sì | Da 8 a 128 caratteri |

La password viene ricevuta dal backend per la successiva elaborazione e memorizzazione sotto forma di hash. Non deve essere salvata in chiaro nel database.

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

### 6.2 Veicolo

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

### 6.3 Alimentazione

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

### 6.4 Condivisione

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

## 6.5 Rifornimento

File: `app/schemas/rifornimento.py`

Il sistema gestisce sia i rifornimenti tradizionali sia le ricariche elettriche attraverso un'unica entità.

Gli schemi Pydantic `RifornimentoCreate`, `RifornimentoUpdate` e `RifornimentoResponse` sono implementati e sottoposti a test. È inoltre implementato il service `app/services/rifornimento_service.py`.

### RifornimentoCreate

Schema utilizzato per la registrazione di un nuovo rifornimento o di una nuova ricarica.

| Campo | Tipo | Obbligatorio | Vincoli |
|---|---|---|---|
| `data_ora` | datetime | Sì | Data e ora dell'operazione |
| `tipo_alimentazione` | int | Sì | Identificativo maggiore di 0 |
| `importo_totale` | Decimal | Sì | Valore ≥ 0, massimo 12 cifre totali e 2 decimali |
| `quantita` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 3 decimali |
| `prezzo_unitario` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 4 decimali |
| `chilometraggio` | int | Sì | Valore ≥ 0 |
| `km_ultimo_rifornimento` | Decimal \| None | No | Valore ≥ 0, massimo 12 cifre totali e 3 decimali |
| `completamento` | Literal | No | `COMPLETO`, `PARZIALE`, `NON_SPECIFICATO` |
| `metodo_pagamento` | Literal \| None | No | `CONTANTI`, `CARTA`, `APP`, `ALTRO`, `NON_SPECIFICATO` |
| `distributore` | str \| None | No | Massimo 150 caratteri |
| `indirizzo` | str \| None | No | Massimo 255 caratteri |
| `identificativo_colonnina` | str \| None | No | Massimo 100 caratteri |
| `tipo_ricarica` | Literal \| None | No | `CASA`, `COLONNINA` |
| `note` | str \| None | No | Testo libero |

Il campo `completamento` assume come valore predefinito `NON_SPECIFICATO`.

Il campo `importo_totale` rappresenta l'importo effettivamente pagato e deve essere sempre fornito.

La quantità è obbligatoria per le alimentazioni non elettriche, mentre può essere omessa per quelle elettriche. Il prezzo unitario può essere omesso.

Il campo `km_ultimo_rifornimento` è facoltativo e permette di specificare il chilometraggio del precedente rifornimento, anche per correggere manualmente il dato.

Gli identificativi dell'utente autore (`created_by`) e del veicolo vengono determinati dal backend in base al contesto della richiesta e non sono campi modificabili attraverso questo schema.

### RifornimentoUpdate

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

- Deve essere specificato almeno un campo da modificare.
- I campi omessi mantengono il valore attualmente memorizzato.
- I campi facoltativi possono essere impostati esplicitamente a NULL.
- I campi obbligatori non possono essere impostati a NULL.
- `veicolo_id` e `tipo_alimentazione` sono modificabili.
- `unita_misura` non è modificabile direttamente: viene derivata dall'alimentazione.
- `created_by` rimane invariato e identifica l'autore originale del rifornimento.
- `created_at` e `updated_at` non sono modificabili tramite questo schema.

La distinzione tra campi omessi e campi esplicitamente impostati a NULL viene gestita attraverso `model_fields_set`. Per applicare le modifiche il service utilizza `model_dump(exclude_unset=True)`.

### Regole applicative implementate nel service

**Accesso e autorizzazioni**

Il service verifica che l'utente abbia accesso al veicolo attraverso la proprietà oppure una condivisione attiva.

| Operazione | Proprietario | Collaboratore |
|---|---|---|
| Visualizzare i rifornimenti | Tutti quelli del veicolo | Tutti quelli del veicolo |
| Creare un rifornimento | Sì | Sì |
| Modificare un rifornimento | Tutti quelli del veicolo | Solo quelli inseriti da lui |
| Eliminare un rifornimento | Tutti quelli del veicolo | No |

Durante una modifica, il service verifica anche l'accesso al veicolo di destinazione, se il rifornimento viene trasferito.

Il collaboratore può trasferire un proprio rifornimento soltanto se dispone dei permessi necessari sul veicolo di origine e su quello di destinazione.

**Controlli sull'alimentazione**

Il service verifica:

- L'esistenza dell'alimentazione selezionata.
- La sua associazione al veicolo interessato.
- La presenza della quantità per le alimentazioni non elettriche.
- La coerenza tra alimentazione e tipo di ricarica.

Un'alimentazione viene considerata elettrica quando la sua `unita_predefinita` è `kWh`.

Per le alimentazioni elettriche, `tipo_ricarica` può assumere i valori `CASA`, `COLONNINA` oppure NULL.

Per le alimentazioni non elettriche, `tipo_ricarica` deve essere NULL. Se un rifornimento viene modificato passando a un'alimentazione non elettrica, il service azzera automaticamente questo campo.

L'unità di misura viene ricavata da `Alimentazione.unita_predefinita`.

**Ricalcoli economici**

Il service applica le seguenti regole:

| Dati modificati | Comportamento |
|---|---|
| `importo_totale` e `quantita` | Ricalcolo di `prezzo_unitario` |
| `prezzo_unitario` e `quantita` | Ricalcolo di `importo_totale` |
| Tutti e tre i valori | `importo_totale` e `quantita` prevalgono; viene ricalcolato `prezzo_unitario` |
| Un solo valore | Gli altri valori rimangono invariati |

I calcoli utilizzano `Decimal` e l'arrotondamento `ROUND_HALF_UP`, rispettando le precisioni previste dal database:

- `importo_totale`: due cifre decimali.
- `prezzo_unitario`: quattro cifre decimali.

Se un ricalcolo non è possibile, ad esempio per una quantità pari a zero quando è necessario effettuare una divisione, il service restituisce un errore HTTP 422.

Il service verifica inoltre che i valori calcolati rispettino i limiti rappresentabili dai rispettivi campi `Numeric(12,2)` e `Numeric(12,4)`.

**Gestione delle transazioni**

Le operazioni di creazione, modifica ed eliminazione vengono eseguite attraverso una transazione. In caso di errore, il service esegue il rollback per evitare che rimangano modifiche parziali nel database.

Il campo `updated_at` viene aggiornato attraverso il comportamento `onupdate` configurato nel modello SQLAlchemy.

**Eliminazione**

L'eliminazione di un rifornimento è consentita esclusivamente al proprietario del veicolo. Il collaboratore non può eliminare rifornimenti, nemmeno quelli inseriti personalmente.

### RifornimentoResponse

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

Lo schema utilizza `ConfigDict(from_attributes=True)`.

**Stato dell'implementazione:** schemi, repository e service implementati e testati. Gli endpoint REST corrispondenti non sono ancora stati realizzati.

### 6.6 Categoria di spesa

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

### 6.7 Spesa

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

## 7. Stato degli schemi, repository, service ed endpoint

Gli schemi Pydantic attualmente realizzati sono:

| Entità | Schema di creazione | Schema di modifica | Schema di risposta |
|---|---|---|---|
| Utente | `UtenteCreate` | Non previsto attualmente | `UtenteResponse` |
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
| Utente | Implementati | Da implementare | Da implementare | Da implementare |
| Veicolo | Implementati | Da implementare | Da implementare | Da implementare |
| Alimentazione | Implementati | Da implementare | Da implementare | Da implementare |
| Condivisione | Implementati | Da implementare | Da implementare | Da implementare |
| Rifornimento | Implementati | Implementato | Implementato e testato | Da implementare |
| Categoria di spesa | Implementati | Implementato | Implementato e testato | Da implementare |
| Spesa | Implementati | Implementato | Implementato e testato | Da implementare |

Sono inoltre presenti i due endpoint di controllo descritti nelle sezioni precedenti:

- `GET /health`
- `GET /health/database`

Non sono ancora stati implementati gli endpoint funzionali per la gestione dei dati.

In particolare, devono ancora essere progettati e realizzati:

- Gli endpoint di registrazione e autenticazione degli utenti.
- Gli endpoint CRUD per i veicoli.
- Gli endpoint per la consultazione delle alimentazioni.
- Gli endpoint per la gestione degli inviti e delle condivisioni.
- Gli endpoint per la registrazione, la modifica, l'eliminazione e la consultazione dei rifornimenti.
- Gli endpoint per la gestione delle categorie di spesa.
- Gli endpoint per la gestione delle spese.
- Gli endpoint per la gestione delle manutenzioni.
- Gli endpoint per la gestione dei promemoria.
- Gli endpoint per la consultazione delle statistiche.
- Gli endpoint necessari alla sincronizzazione dei dati con l'applicazione Android.

La progettazione degli schemi e l'implementazione dei relativi service non implicano che le funzionalità siano già accessibili attraverso richieste HTTP. Gli endpoint dovranno integrare i service, le dipendenze per il database e i controlli di autenticazione e autorizzazione.

## 8. Aggiornamento del documento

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

La documentazione degli endpoint deve rimanere coerente con il codice effettivamente implementato. Gli elementi ancora in fase di progettazione devono essere identificati come tali e non descritti come funzionalità già disponibili.

**Stato del documento:** versione aggiornata – 18 dicembre 2026.