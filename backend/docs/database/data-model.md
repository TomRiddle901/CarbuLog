# Modello dei dati – CarbuLog

**Percorso:** `backend/docs/database/data-model.md`  
**Database:** MariaDB 11.4  
**ORM:** SQLAlchemy 2  
**Gestione delle migrazioni:** Alembic  
**Stato:** modelli ORM implementati; migrazioni generate e applicate; schema MariaDB verificato.

---

## 1. Introduzione

Questo documento descrive il modello dei dati dell'applicazione CarbuLog.

Il modello definisce le entità principali, i relativi attributi, le relazioni tra le tabelle e i vincoli necessari per garantire la coerenza delle informazioni.

Il database è progettato per gestire:

- Account degli utenti.
- Veicoli registrati dagli utenti.
- Condivisione dei veicoli.
- Tipologie di alimentazione.
- Rifornimenti e ricariche elettriche.
- Spese e relative categorie.
- Interventi di manutenzione.
- Promemoria.
- Sessioni di autenticazione.

L'applicazione Android non comunica direttamente con MariaDB. Tutte le operazioni vengono gestite dal backend attraverso API REST.

## 2. Entità del database

### 2.1 UTENTE

Contiene le informazioni degli utenti registrati.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_utente` | INT | PK | Identificativo univoco |
| `nome` | VARCHAR(100) | NOT NULL | Nome dell'utente |
| `email` | VARCHAR | UNIQUE, NOT NULL | Indirizzo email |
| `password_hash` | VARCHAR | NOT NULL | Hash della password |
| `data_creazione` | DATETIME | NOT NULL | Data di creazione dell'account |

La password non viene memorizzata in chiaro. Il backend conserva esclusivamente il relativo hash generato mediante Argon2.

L'indirizzo email deve essere univoco.

### 2.2 VEICOLO

Contiene i dati dei veicoli registrati dagli utenti.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_veicolo` | INT | PK | Identificativo del veicolo |
| `proprietario_id` | INT | FK, NOT NULL | Utente proprietario |
| `nome_personalizzato` | VARCHAR(100) | NOT NULL | Nome assegnato al veicolo |
| `marca` | VARCHAR(100) | NOT NULL | Marca |
| `modello` | VARCHAR(100) | NOT NULL | Modello |
| `targa` | VARCHAR(20) | NULL | Targa |
| `anno` | INT | NULL | Anno di immatricolazione |
| `chilometraggio` | INT | NULL | Chilometraggio attuale |
| `data_creazione` | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Data di registrazione |

Il proprietario viene identificato attraverso `proprietario_id`, che fa riferimento a `UTENTE`.

I dati obbligatori del veicolo sono:

- Nome personalizzato.
- Marca.
- Modello.
- Almeno una tipologia di alimentazione associata.

Targa, anno e chilometraggio sono facoltativi.

Il proprietario non viene inserito nella tabella CONDIVISIONE: i suoi permessi derivano direttamente dalla relazione con VEICOLO.

La relazione tra UTENTE e VEICOLO è uno-a-molti: un utente può possedere più veicoli, mentre ogni veicolo ha un solo proprietario.

### 2.3 CONDIVISIONE

Gestisce la condivisione dei veicoli con utenti diversi dal proprietario.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_condivisione` | INT | PK | Identificativo della condivisione |
| `utente_id` | INT | FK, NOT NULL | Utente invitato |
| `veicolo_id` | INT | FK, NOT NULL | Veicolo condiviso |
| `ruolo` | VARCHAR | NOT NULL | Ruolo assegnato |
| `stato` | VARCHAR | NOT NULL | Stato della condivisione |
| `data_invito` | DATETIME | NOT NULL | Data di invio dell'invito |
| `data_inizio` | DATETIME | NULL | Data di attivazione |
| `data_fine` | DATETIME | NULL | Data di revoca |

Il sistema prevede esclusivamente il ruolo:

- `COLLABORATORE`

Il ruolo è controllato dal vincolo CHECK `ck_condivisione_ruolo`.

Il valore predefinito `COLLABORATORE` viene applicato a livello ORM e non costituisce un default definito direttamente nel database.

La coppia `utente_id` e `veicolo_id` è soggetta al vincolo UNIQUE `uq_condivisione_utente_veicolo`.

Può quindi esistere al massimo una riga per la stessa coppia finché tale riga non viene eliminata, indipendentemente dallo stato.

#### 2.3.1 Stati della condivisione

Il campo `stato` ammette:

- `IN_ATTESA`: invito inviato ma non ancora accettato.
- `ATTIVA`: collaborazione accettata.
- `REVOCATA`: collaborazione revocata dal proprietario.

Non sono previsti gli stati `RIFIUTATA` e `SCADUTA`.

#### 2.3.2 Gestione delle date

- `data_invito` registra il momento di invio dell'invito. È obbligatoria e immutabile.
- `data_inizio` viene valorizzata quando la collaborazione diventa attiva.
- `data_fine` viene valorizzata quando la collaborazione viene revocata.

#### 2.3.3 Ciclo di vita

La creazione di un invito genera una riga con:

- `stato = IN_ATTESA`.
- `data_invito` valorizzata.
- `data_inizio = NULL`.
- `data_fine = NULL`.

L'accettazione dell'invito imposta:

- `stato = ATTIVA`.
- `data_inizio` alla data e ora dell'accettazione.

La revoca imposta:

- `stato = REVOCATA`.
- `data_fine` alla data e ora della revoca.

Una collaborazione revocata può essere ripristinata entro 30 giorni. Il ripristino riutilizza la stessa riga, imposta nuovamente `stato = ATTIVA`, aggiorna `data_inizio` e azzera `data_fine`.

`data_invito` rimane invariata durante il ripristino.

Non viene conservato uno storico dei precedenti periodi di attivazione e revoca.

#### 2.3.4 Annullamento e scadenza degli inviti

Il proprietario può annullare un invito ancora in stato `IN_ATTESA`, eliminando la relativa riga.

Gli inviti in attesa scadono dopo 30 giorni dalla data di invio. Alla scadenza la riga viene eliminata.

Anche le collaborazioni in stato `REVOCATA` vengono eliminate se non ripristinate entro 30 giorni dalla revoca.

Dopo l'eliminazione della riga è possibile inviare un nuovo invito alla stessa coppia utente-veicolo.

La verifica e la pulizia delle righe scadute sono attualmente gestite dal service delle condivisioni durante le operazioni pertinenti. Non è ancora stato implementato un processo periodico dedicato.

#### 2.3.5 Permessi

**Proprietario:**

- Visualizza il veicolo e i relativi dati.
- Inserisce, modifica ed elimina qualsiasi rifornimento.
- Inserisce, modifica ed elimina tutte le spese.
- Inserisce, modifica ed elimina tutte le manutenzioni.
- Gestisce le condivisioni.
- Modifica i dati del veicolo.
- Elimina il veicolo.

**Collaboratore:**

- Visualizza il veicolo, i rifornimenti, le spese, le manutenzioni e le statistiche disponibili.
- Inserisce rifornimenti, spese e manutenzioni.
- Modifica esclusivamente i propri rifornimenti, le proprie spese e le proprie manutenzioni.
- Può eliminare esclusivamente le proprie spese e le proprie manutenzioni.
- Non può eliminare rifornimenti.
- Non può modificare o eliminare il veicolo.
- Non può gestire gli inviti e le condivisioni.

**Promemoria**

- Il proprietario può visualizzare, creare, modificare ed eliminare tutti i promemoria del veicolo.
- Il collaboratore può visualizzare tutti i promemoria e crearne di nuovi.
- Il collaboratore può modificare ed eliminare esclusivamente i promemoria da lui creati.

L'autore viene identificato tramite `utente_id`.

I controlli di autorizzazione sono responsabilità del backend.

I controlli di autorizzazione sono responsabilità del backend.

### 2.4 ALIMENTAZIONE

Contiene le tipologie di alimentazione supportate dall'applicazione.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_alimentazione` | INT | PK | Identificativo |
| `nome` | VARCHAR(50) | UNIQUE, NOT NULL | Nome dell'alimentazione |
| `unita_predefinita` | VARCHAR(10) | NOT NULL | Unità di misura predefinita |

Questa tabella permette di gestire differenti tipologie di alimentazione senza modificare la struttura del database.

Il valore convenzionale `ELETTRICO` identifica l'alimentazione elettrica.

L'unità predefinita viene utilizzata come riferimento per la quantità registrata nei rifornimenti.

Le tipologie sono gestite centralmente. Non è previsto, al momento, un endpoint per la loro creazione o modifica da parte degli utenti.

### 2.5 VEICOLO_ALIMENTAZIONE

Tabella associativa che realizza la relazione molti-a-molti tra VEICOLO e ALIMENTAZIONE.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `veicolo_id` | INT | PK, FK | Identificativo del veicolo |
| `alimentazione_id` | INT | PK, FK | Identificativo dell'alimentazione |

La chiave primaria è composta da entrambi gli attributi.

La tabella consente di associare più tipologie di alimentazione allo stesso veicolo e di utilizzare una stessa tipologia per più veicoli.

Ogni veicolo deve avere almeno una tipologia di alimentazione associata.

Questa condizione viene verificata dal backend: la presenza di una chiave esterna non garantisce da sola che ogni veicolo abbia almeno una riga nella tabella associativa.

### 2.6 RIFORNIMENTO

Contiene le informazioni relative ai rifornimenti di carburante e alle ricariche elettriche.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_rifornimento` | INT | PK | Identificativo |
| `veicolo_id` | INT | FK, NOT NULL | Veicolo interessato |
| `created_by` | INT | FK, NOT NULL | Utente autore |
| `data_ora` | DATETIME | NOT NULL | Data e ora dell'operazione |
| `tipo_alimentazione` | INT | FK, NOT NULL | Tipologia di alimentazione |
| `importo_totale` | DECIMAL(12,2) | NOT NULL, CHECK >= 0 | Importo pagato |
| `quantita` | DECIMAL(12,3) | NULL, CHECK >= 0 | Quantità acquistata |
| `unita_misura` | VARCHAR | NULL | Unità di misura |
| `prezzo_unitario` | DECIMAL(12,4) | NULL, CHECK >= 0 | Prezzo per unità |
| `chilometraggio` | INT | NOT NULL | Chilometraggio del veicolo |
| `km_ultimo_rifornimento` | DECIMAL(12,3) | NULL | Chilometraggio precedente |
| `completamento` | VARCHAR | NOT NULL, CHECK | Stato del rifornimento |
| `metodo_pagamento` | VARCHAR | NULL, CHECK | Metodo di pagamento |
| `distributore` | VARCHAR(150) | NULL | Distributore o operatore |
| `indirizzo` | VARCHAR(255) | NULL | Indirizzo dell'operazione |
| `identificativo_colonnina` | VARCHAR(100) | NULL | Identificativo della colonnina |
| `tipo_ricarica` | VARCHAR | NULL, CHECK | Tipologia di ricarica |
| `note` | TEXT | NULL | Annotazioni |
| `created_at` | DATETIME | NOT NULL | Data di creazione |
| `updated_at` | DATETIME | NOT NULL | Data dell'ultima modifica |

#### 2.6.1 Importo e quantità

`importo_totale` rappresenta l'importo effettivamente pagato e deve essere sempre registrato.

La quantità e il prezzo unitario sono gestiti in modo condizionale:

- Per le alimentazioni non elettriche la quantità è obbligatoria secondo le regole applicative.
- Per l'energia elettrica la quantità in kWh è facoltativa.
- Il prezzo unitario è facoltativo.
- È possibile registrare una ricarica elettrica indicando soltanto l'importo totale.
- L'unità di misura deve essere coerente con l'alimentazione.

Le precisioni concordate sono:

| Campo | Tipo | Precisione |
|---|---|---|
| Importo totale | DECIMAL(12,2) | 2 cifre decimali |
| Quantità | DECIMAL(12,3) | 3 cifre decimali |
| Prezzo unitario | DECIMAL(12,4) | 4 cifre decimali |
| Chilometraggio precedente | DECIMAL(12,3) | 3 cifre decimali |

Quando quantità e prezzo unitario sono disponibili, l'applicazione può proporre il calcolo:

`importo = quantità × prezzo unitario`

Il risultato deve rimanere modificabile dall'utente.

Il calcolo non è obbligatorio, perché il prezzo effettivamente pagato può comprendere componenti aggiuntive.

#### 2.6.2 Chilometraggio

Il chilometraggio del veicolo al momento dell'operazione è obbligatorio.

Il chilometraggio del precedente rifornimento è facoltativo.

L'applicazione può calcolare:

`km percorsi = chilometraggio attuale − km precedente`

Il risultato può essere modificato dall'utente.

Al primo rifornimento non è necessario indicare il chilometraggio precedente.

Le regole complete per la gestione delle correzioni dei chilometraggi devono ancora essere definite.

#### 2.6.3 Completamento

Il campo `completamento` ammette:

- `COMPLETO`
- `PARZIALE`
- `NON_SPECIFICATO`

Il vincolo CHECK `ck_rifornimento_completamento` impedisce valori differenti.

#### 2.6.4 Metodo di pagamento

Il campo `metodo_pagamento` è facoltativo e ammette:

- `CONTANTI`
- `CARTA`
- `APP`
- `ALTRO`
- `NON_SPECIFICATO`
- `NULL`

Il vincolo CHECK `ck_rifornimento_metodo_pagamento` controlla i valori ammessi.

#### 2.6.5 Tipologia di ricarica

Il campo `tipo_ricarica` è nullable e ammette:

- `CASA`
- `COLONNINA`
- `NULL`

Viene utilizzato esclusivamente per l'alimentazione elettrica.

Per le alimentazioni non elettriche deve rimanere `NULL`.

Il vincolo CHECK `ck_rifornimento_tipo_ricarica` controlla i valori ammessi, mentre il backend verifica la coerenza con la tipologia di alimentazione.

#### 2.6.6 Distributore e posizione

Il nome del distributore o dell'operatore è facoltativo.

Non è prevista una rubrica nazionale dei distributori.

L'indirizzo è facoltativo. Non è prevista la memorizzazione delle coordinate GPS.

L'identificativo della colonnina è facoltativo.

#### 2.6.7 Vincoli numerici

Il modello ORM definisce i seguenti vincoli CHECK:

| Vincolo | Condizione |
|---|---|
| `ck_rifornimento_completamento` | Valori ammessi del completamento |
| `ck_rifornimento_metodo_pagamento` | Valori ammessi del metodo di pagamento oppure NULL |
| `ck_rifornimento_tipo_ricarica` | CASA, COLONNINA oppure NULL |
| `ck_rifornimento_importo_non_negativo` | Importo totale >= 0 |
| `ck_rifornimento_quantita_non_negativa` | Quantità NULL oppure >= 0 |
| `ck_rifornimento_prezzo_unitario_non_negativo` | Prezzo unitario NULL oppure >= 0 |

La coerenza tra alimentazione, quantità, unità di misura e tipologia di ricarica viene verificata dal backend.

#### 2.6.8 Gestione delle modifiche

Non viene mantenuto uno storico dettagliato delle modifiche ai rifornimenti.

Il database conserva:

- `created_at`: data di creazione del record.
- `updated_at`: data dell'ultima modifica.

`updated_at` viene inizializzato automaticamente dal database.

Nel modello ORM SQLAlchemy viene inoltre utilizzata l'opzione `onupdate=func.now()`.

Questa opzione viene applicata quando la modifica avviene attraverso SQLAlchemy. Non costituisce un trigger MariaDB e non garantisce l'aggiornamento in caso di modifiche effettuate direttamente sul database.

Non viene implementata una tabella AUDIT_LOG.

### 2.7 CATEGORIA_SPESA

Contiene le categorie utilizzate per classificare le spese.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_categoria` | INT | PK | Identificativo |
| `utente_id` | INT | FK, NULL | Proprietario della categoria |
| `categoria_padre_id` | INT | FK, NULL | Categoria superiore |
| `nome` | VARCHAR(200) | NOT NULL | Nome della categoria |
| `descrizione` | TEXT | NULL | Descrizione |

Le categorie possono essere predefinite oppure personalizzate.

- **Categorie predefinite:** hanno `utente_id = NULL` e appartengono al sistema.
- **Categorie personalizzate:** hanno `utente_id` valorizzato con l'identificativo dell'utente che le ha create.

#### 2.7.1 Gerarchia

La relazione ricorsiva tramite `categoria_padre_id` permette di creare una struttura gerarchica con un massimo di due livelli:

- Categoria principale: `categoria_padre_id = NULL`.
- Sottocategoria: appartiene a una categoria principale.

Non sono ammesse sottocategorie di altre sottocategorie.

Il controllo della profondità massima viene effettuato dal backend.

#### 2.7.2 Unicità dei nomi

Il modello ORM definisce il vincolo UNIQUE composto:

`uq_categoria_spesa_utente_padre_nome`

Il vincolo comprende:

- `utente_id`
- `categoria_padre_id`
- `nome`

L'unicità viene quindi valutata nell'ambito dello stesso utente e della stessa categoria padre.

Le categorie predefinite e quelle personali appartengono ad ambiti distinti.

MariaDB consente più valori NULL all'interno di un vincolo UNIQUE composto. Per questo motivo il service esegue anche controlli applicativi per gestire i casi con campi nullable.

La collation del campo `nome` è `utf8mb4_uca1400_as_ci`: il confronto è case-insensitive e accent-sensitive.

Il service rimuove gli spazi esterni dal nome prima del salvataggio.

#### 2.7.3 Eliminazione

La relazione ricorsiva tra categoria e sottocategorie utilizza `ON DELETE RESTRICT`.

Anche la relazione tra CATEGORIA_SPESA e SPESA utilizza `ON DELETE RESTRICT`.

Di conseguenza:

- Una categoria principale non può essere eliminata finché contiene sottocategorie.
- Una categoria non può essere eliminata finché è utilizzata da una o più spese.

### 2.8 SPESA

Contiene le spese sostenute per i veicoli.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_spesa` | INT | PK | Identificativo |
| `veicolo_id` | INT | FK, NOT NULL, ON DELETE CASCADE | Veicolo interessato |
| `utente_id` | INT | FK, NOT NULL, ON DELETE RESTRICT | Utente autore |
| `categoria_id` | INT | FK, NOT NULL, ON DELETE RESTRICT | Categoria |
| `importo` | DECIMAL(12,2) | NOT NULL, CHECK >= 0 | Importo |
| `data_spesa` | DATE | NOT NULL | Data della spesa |
| `descrizione` | TEXT | NULL | Descrizione |

Ogni spesa è associata a un veicolo, a un utente e a una categoria.

L'importo viene memorizzato con due cifre decimali.

Il vincolo CHECK `ck_spesa_importo_non_negativo` impedisce importi inferiori a zero.

#### 2.8.1 Autorizzazioni

- Il proprietario può visualizzare, creare, modificare ed eliminare tutte le spese del proprio veicolo.
- Il collaboratore può visualizzare tutte le spese e crearne di nuove.
- Il collaboratore può modificare ed eliminare esclusivamente le proprie spese.

Il backend verifica inoltre che la categoria sia predefinita oppure personale e appartenente all'utente autenticato.

#### 2.8.2 Vincoli di cancellazione

- L'eliminazione di un veicolo elimina le spese associate (`ON DELETE CASCADE`).
- L'eliminazione dell'utente autore viene impedita finché esistono spese associate (`ON DELETE RESTRICT`).
- L'eliminazione della categoria viene impedita finché è utilizzata da una spesa (`ON DELETE RESTRICT`).

### 2.9 MANUTENZIONE

Contiene gli interventi di manutenzione già effettuati sui veicoli.

Ogni manutenzione è associata a un veicolo e all'utente che ha registrato l'intervento.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_manutenzione` | INT | PK | Identificativo |
| `veicolo_id` | INT | FK, NOT NULL, ON DELETE CASCADE | Veicolo interessato |
| `utente_id` | INT | FK, NOT NULL, ON DELETE RESTRICT | Utente autore |
| `tipo` | VARCHAR(100) | NOT NULL | Tipologia dell'intervento |
| `descrizione` | TEXT | NOT NULL | Descrizione dell'intervento |
| `data_intervento` | DATE | NOT NULL | Data dell'intervento |
| `chilometraggio` | INT | NULL | Chilometraggio al momento dell'intervento |
| `costo` | DECIMAL(12,2) | NULL, CHECK >= 0 | Costo dell'intervento |
| `prossima_scadenza` | DATE | NULL | Data della prossima scadenza |
| `prossimo_chilometraggio` | INT | NULL | Chilometraggio della prossima scadenza |

#### 2.9.1 Tipologia e descrizione

Il campo `tipo` è un testo libero con lunghezza massima di 100 caratteri.

Può identificare, ad esempio:

- Tagliando.
- Cambio pneumatici.
- Sostituzione delle pastiglie dei freni.
- Revisione.
- Riparazione.

La descrizione è obbligatoria e consente di registrare ulteriori informazioni sull'intervento.

#### 2.9.2 Data, chilometraggio e costo

La data dell'intervento è obbligatoria.

Il chilometraggio e il costo sono facoltativi.

Il costo, quando valorizzato, non può essere negativo. Il modello ORM definisce il vincolo CHECK `ck_manutenzione_costo_non_negativo`.

Il costo viene memorizzato con due cifre decimali.

#### 2.9.3 Scadenze

La manutenzione può contenere due informazioni indipendenti:

- `prossima_scadenza`: data della prossima scadenza.
- `prossimo_chilometraggio`: chilometraggio previsto per il prossimo intervento.

Entrambi i campi sono nullable.

È possibile valorizzare soltanto la data, soltanto il chilometraggio, entrambi oppure nessuno dei due.

Le scadenze descrivono informazioni associate a un intervento già effettuato. Non generano automaticamente record nella tabella PROMEMORIA.

I promemoria vengono creati separatamente dall'utente.

#### 2.9.4 Autorizzazioni

**Proprietario:**

- Visualizza tutte le manutenzioni del veicolo.
- Crea nuove manutenzioni.
- Modifica qualsiasi manutenzione.
- Elimina qualsiasi manutenzione.

**Collaboratore:**

- Visualizza tutte le manutenzioni del veicolo.
- Crea nuove manutenzioni.
- Modifica esclusivamente le manutenzioni da lui create.
- Elimina esclusivamente le manutenzioni da lui create.

L'autore viene identificato tramite `utente_id`.

I controlli di autorizzazione vengono effettuati dal backend.

#### 2.9.5 Vincoli di cancellazione

- L'eliminazione di un veicolo elimina le manutenzioni associate (`ON DELETE CASCADE`).
- L'eliminazione dell'utente autore viene impedita finché esistono manutenzioni associate (`ON DELETE RESTRICT`).

### 2.10 PROMEMORIA

Contiene i promemoria associati ai veicoli.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_promemoria` | INT | PK | Identificativo |
| `veicolo_id` | INT | FK, NOT NULL, ON DELETE CASCADE | Veicolo interessato |
| `utente_id` | INT | FK, NOT NULL, ON DELETE RESTRICT | Utente autore |
| `titolo` | VARCHAR(150) | NOT NULL | Titolo del promemoria |
| `descrizione` | TEXT | NULL | Descrizione facoltativa |
| `data_scadenza` | DATE | NULL | Scadenza temporale |
| `chilometraggio_scadenza` | INT | NULL, CHECK >= 0 | Scadenza chilometrica |
| `stato` | VARCHAR(20) | NOT NULL, CHECK | Stato del promemoria |

Un promemoria può avere una scadenza temporale, una scadenza basata sul chilometraggio oppure entrambe.

Almeno una tra `data_scadenza` e `chilometraggio_scadenza` deve essere valorizzata.

Il chilometraggio di scadenza, quando specificato, non può essere negativo.

Il modello ORM definisce i seguenti vincoli CHECK:

- `ck_promemoria_almeno_una_scadenza`
- `ck_promemoria_chilometraggio_non_negativo`
- `ck_promemoria_stato`

Il campo `stato` ammette:

- `ATTIVO`
- `COMPLETATO`
- `ARCHIVIATO`

**Autorizzazioni**

**Proprietario:**

- Visualizza tutti i promemoria del veicolo.
- Crea nuovi promemoria.
- Modifica qualsiasi promemoria.
- Elimina qualsiasi promemoria.

**Collaboratore:**

- Visualizza tutti i promemoria del veicolo.
- Crea nuovi promemoria.
- Modifica esclusivamente i promemoria da lui creati.
- Elimina esclusivamente i promemoria da lui creati.

L'autore viene identificato tramite `utente_id`.

I controlli di autorizzazione vengono effettuati dal backend.

**Vincoli di cancellazione**

- L'eliminazione del veicolo comporta l'eliminazione dei promemoria associati (`ON DELETE CASCADE`).
- L'eliminazione dell'utente autore viene impedita finché esistono promemoria a lui associati (`ON DELETE RESTRICT`).

### 2.11 SESSIONE

Contiene le sessioni di autenticazione degli utenti.

Ogni sessione è associata a un utente e consente di gestire il rinnovo e la revoca dei token.

I dati della sessione comprendono:

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| `id_sessione` | INT | PK | Identificativo della sessione |
| `utente_id` | INT | FK, NOT NULL | Utente associato |
| `refresh_token_hash` | VARCHAR | NOT NULL | Hash SHA-256 del refresh token |
| `data_creazione` | DATETIME | NOT NULL | Data di creazione |
| `data_scadenza` | DATETIME | NOT NULL | Scadenza della sessione |
| `ultimo_utilizzo` | DATETIME | NULL | Ultimo utilizzo o rinnovo |
| `data_revoca` | DATETIME | NULL | Data di eventuale revoca |

Il refresh token originale non viene memorizzato in chiaro.

Il backend calcola l'hash SHA-256 del token e lo utilizza per individuare la sessione corrispondente.

Il rinnovo comporta la sostituzione dell'hash precedente con quello del nuovo refresh token.

Il logout valorizza `data_revoca`.

La durata predefinita del refresh token è di 30 giorni.

## 3. Relazioni tra le entità

Le principali relazioni del database sono:

| Entità principale | Entità collegata | Tipo di relazione | Descrizione |
|---|---|---|---|
| UTENTE | VEICOLO | 1:N | Un utente può possedere più veicoli |
| UTENTE | CONDIVISIONE | 1:N | Un utente può ricevere più condivisioni |
| VEICOLO | CONDIVISIONE | 1:N | Un veicolo può essere condiviso con più utenti |
| VEICOLO | ALIMENTAZIONE | N:M | Un veicolo può avere più alimentazioni |
| VEICOLO | RIFORNIMENTO | 1:N | Un veicolo può avere più rifornimenti |
| UTENTE | RIFORNIMENTO | 1:N | Un utente può registrare più rifornimenti |
| ALIMENTAZIONE | RIFORNIMENTO | 1:N | Una tipologia può essere utilizzata in più rifornimenti |
| VEICOLO | SPESA | 1:N | Un veicolo può avere più spese |
| UTENTE | SPESA | 1:N | Un utente può registrare più spese |
| CATEGORIA_SPESA | SPESA | 1:N | Una categoria può classificare più spese |
| CATEGORIA_SPESA | CATEGORIA_SPESA | 1:N | Una categoria principale può avere più sottocategorie |
| VEICOLO | MANUTENZIONE | 1:N | Un veicolo può avere più interventi |
| UTENTE | MANUTENZIONE | 1:N | Un utente può registrare più interventi |
| VEICOLO | PROMEMORIA | 1:N | Un veicolo può avere più promemoria |
| UTENTE | PROMEMORIA | 1:N | Un utente può creare più promemoria |
| UTENTE | SESSIONE | 1:N | Un utente può avere più sessioni |

### 3.1 Relazioni e proprietà

**UTENTE – VEICOLO**

Ogni veicolo appartiene a un unico proprietario. Il proprietario è identificato da `proprietario_id`.

**UTENTE – CONDIVISIONE – VEICOLO**

La tabella CONDIVISIONE realizza la relazione tra utenti e veicoli condivisi.

Il ruolo previsto è esclusivamente `COLLABORATORE`.

**VEICOLO – VEICOLO_ALIMENTAZIONE – ALIMENTAZIONE**

La tabella associativa realizza una relazione molti-a-molti.

Ogni veicolo deve avere almeno un'alimentazione associata.

**VEICOLO – RIFORNIMENTO**

Ogni rifornimento appartiene a un veicolo ed è registrato da un utente. La tipologia di alimentazione viene identificata tramite una chiave esterna verso ALIMENTAZIONE.

**CATEGORIA_SPESA**

La relazione ricorsiva permette una gerarchia con un massimo di due livelli.

Le categorie possono essere predefinite oppure personali.

**VEICOLO – SPESA, MANUTENZIONE E PROMEMORIA**

Ogni elemento è associato a un veicolo e a un utente autore.

**UTENTE – SESSIONE**

Ogni sessione appartiene a un utente. Un utente può avere più sessioni attive o revocate.

## 4. Regole di cancellazione

Le relazioni tra le entità prevedono le seguenti regole:

- VEICOLO verso VEICOLO_ALIMENTAZIONE: `ON DELETE CASCADE`.
- VEICOLO verso CONDIVISIONE: `ON DELETE CASCADE`.
- VEICOLO verso RIFORNIMENTO: `ON DELETE CASCADE`.
- VEICOLO verso SPESA: `ON DELETE CASCADE`.
- VEICOLO verso MANUTENZIONE: `ON DELETE CASCADE`.
- VEICOLO verso PROMEMORIA: `ON DELETE CASCADE`.
- UTENTE verso VEICOLO: `ON DELETE RESTRICT`.
- UTENTE verso CONDIVISIONE: `ON DELETE CASCADE`.
- UTENTE verso RIFORNIMENTO: `ON DELETE RESTRICT`.
- UTENTE verso SPESA: `ON DELETE RESTRICT`.
- UTENTE verso MANUTENZIONE: `ON DELETE RESTRICT`.
- UTENTE verso PROMEMORIA: `ON DELETE RESTRICT`.
- UTENTE verso SESSIONE: secondo la relazione definita nel modello SESSIONE.
- CATEGORIA_SPESA verso sottocategorie: `ON DELETE RESTRICT`.
- CATEGORIA_SPESA verso SPESA: `ON DELETE RESTRICT`.
- ALIMENTAZIONE verso VEICOLO_ALIMENTAZIONE: `ON DELETE RESTRICT`.
- ALIMENTAZIONE verso RIFORNIMENTO: `ON DELETE RESTRICT`.

L'eliminazione di una condivisione non comporta l'eliminazione del veicolo né dei relativi dati.

Le righe di RIFORNIMENTO, SPESA, MANUTENZIONE e PROMEMORIA non dipendono dalla riga CONDIVISIONE. La loro conservazione non viene modificata dall'accettazione, dalla revoca o dall'eliminazione di una condivisione.

Le statistiche sono derivate dai dati storici e non dipendono dalla presenza di una condivisione attiva.

Le foreign key che non specificano un'azione `ON DELETE` esplicita utilizzano il comportamento predefinito di MariaDB/InnoDB, equivalente a `RESTRICT`/`NO ACTION`.

## 5. Vincoli di integrità e controlli applicativi

Il database e il backend collaborano per garantire la coerenza dei dati.

### 5.1 Vincoli a livello database

**Condivisioni**

- `ck_condivisione_ruolo`: ammette esclusivamente `COLLABORATORE`.
- `ck_condivisione_stato`: ammette `IN_ATTESA`, `ATTIVA` e `REVOCATA`.
- `uq_condivisione_utente_veicolo`: impedisce duplicati della coppia utente-veicolo finché la riga esiste.

**Rifornimenti**

- `ck_rifornimento_completamento`.
- `ck_rifornimento_metodo_pagamento`.
- `ck_rifornimento_tipo_ricarica`.
- `ck_rifornimento_importo_non_negativo`.
- `ck_rifornimento_quantita_non_negativa`.
- `ck_rifornimento_prezzo_unitario_non_negativo`.

**Spese**

- `ck_spesa_importo_non_negativo`.

**Manutenzioni**

- `ck_manutenzione_costo_non_negativo`.

**Promemoria**

- `ck_promemoria_stato`.
- `ck_promemoria_almeno_una_scadenza`.
- `ck_promemoria_chilometraggio_non_negativo`.

**Categorie di spesa**

- `uq_categoria_spesa_utente_padre_nome`.

Il vincolo garantisce l'unicità della combinazione di proprietario, categoria padre e nome. I casi che comprendono valori NULL richiedono ulteriori controlli applicativi.

**Integrità referenziale**

Le chiavi esterne garantiscono l'esistenza dei record collegati e applicano le regole di cancellazione definite nel modello.

### 5.2 Controlli affidati al backend

Alcune regole non possono essere garantite esclusivamente attraverso vincoli sulle singole colonne.

**Veicoli e alimentazioni**

1. Ogni veicolo deve essere associato a un proprietario esistente.
2. Ogni veicolo deve avere almeno un tipo di alimentazione associato.
3. Non devono essere associate due volte le stesse alimentazioni.
4. Le alimentazioni indicate devono esistere.

**Condivisioni e autorizzazioni**

5. L'accettazione di un invito porta la condivisione da `IN_ATTESA` ad `ATTIVA`.
6. La revoca porta la condivisione a `REVOCATA` e blocca immediatamente l'accesso.
7. Una collaborazione revocata può essere ripristinata entro 30 giorni utilizzando la stessa riga.
8. Il ripristino riattiva immediatamente la collaborazione, aggiorna `data_inizio` e azzera `data_fine`, mantenendo invariata `data_invito`.
9. Gli inviti in attesa possono essere annullati dal proprietario.
10. Gli inviti in attesa scadono dopo 30 giorni e devono essere eliminati.
11. Le collaborazioni revocate non ripristinate entro 30 giorni devono essere eliminate.
12. Dopo l'eliminazione di una condivisione scaduta è possibile inviare un nuovo invito.
13. Il collaboratore può modificare esclusivamente i propri rifornimenti, le proprie spese e le proprie manutenzioni.
14. Il collaboratore non può eliminare rifornimenti.
15. Il collaboratore non può modificare o eliminare il veicolo.
16. Il collaboratore può eliminare soltanto le proprie spese e le proprie manutenzioni.

**Rifornimenti**

17. Ogni rifornimento deve riferirsi a un veicolo, a un utente e a un'alimentazione esistenti.
18. L'alimentazione deve essere associata al veicolo.
19. Le alimentazioni non elettriche richiedono la quantità.
20. Le alimentazioni elettriche possono essere registrate senza quantità.
21. L'unità di misura deve essere coerente con l'alimentazione.
22. Il tipo di ricarica deve rispettare le regole previste per l'alimentazione elettrica.
23. Il chilometraggio deve rispettare le regole applicative.

**Categorie di spesa**

24. La gerarchia deve rispettare la profondità massima di due livelli.
25. I nomi devono essere univoci nell'ambito dello stesso utente e della stessa categoria padre.
26. Non è consentito creare sottocategorie di categorie personali appartenenti ad altri utenti.
27. Le categorie predefinite possono essere utilizzate da tutti gli utenti.

**Manutenzioni**

28. Ogni manutenzione deve essere associata a un veicolo accessibile all'utente autenticato.
29. Il tipo e la descrizione non possono essere vuoti.
30. Il collaboratore può modificare ed eliminare soltanto le manutenzioni di cui è autore.
31. Le scadenze temporali e chilometriche possono essere valorizzate indipendentemente.
32. Le scadenze registrate in una manutenzione non generano automaticamente promemoria.
33. Il collaboratore può modificare ed eliminare soltanto i promemoria di cui è autore.

### 5.3 Gestione delle scadenze delle condivisioni

Il backend gestisce la scadenza degli inviti e delle collaborazioni revocate durante le operazioni pertinenti al modulo Condivisioni.

La pulizia viene eseguita su richiesta e non dipende attualmente da un processo periodico dedicato.

La rimozione delle righe scadute deve interessare esclusivamente la tabella CONDIVISIONE.

L'eliminazione di una condivisione non deve modificare o cancellare rifornimenti, spese, manutenzioni, promemoria o dati utilizzati per le statistiche.

## 6. Decisioni progettuali

### 6.1 Utenti e condivisioni

- Il proprietario è identificato tramite `VEICOLO.proprietario_id`.
- La condivisione è gestita tramite CONDIVISIONE.
- È previsto esclusivamente il ruolo `COLLABORATORE`.
- Gli stati sono `IN_ATTESA`, `ATTIVA` e `REVOCATA`.
- La coppia utente-veicolo è univoca finché esiste la riga.
- Gli inviti in attesa scadono dopo 30 giorni.
- Le collaborazioni revocate possono essere ripristinate entro 30 giorni.
- Il ripristino riattiva immediatamente la collaborazione sulla stessa riga.
- La rimozione della condivisione non elimina i dati del veicolo.

### 6.2 Veicoli e alimentazioni

- Le alimentazioni sono gestite tramite una tabella dedicata.
- Il valore convenzionale `ELETTRICO` identifica l'alimentazione elettrica.
- Un veicolo può avere più alimentazioni.
- Ogni veicolo deve avere almeno un'alimentazione.
- Nome personalizzato, marca, modello e almeno un'alimentazione sono obbligatori.
- Gli altri dati del veicolo sono facoltativi.

### 6.3 Rifornimenti e ricariche

- RIFORNIMENTO gestisce carburanti e ricariche elettriche.
- L'importo totale rappresenta sempre il valore effettivamente pagato.
- La quantità può essere omessa per le ricariche elettriche.
- Il prezzo unitario è facoltativo.
- Il tipo di ricarica è utilizzato esclusivamente per l'alimentazione elettrica.
- Il chilometraggio del veicolo è obbligatorio.
- Non viene mantenuto uno storico dettagliato delle modifiche.
- Non vengono memorizzate coordinate GPS o fotografie.

### 6.4 Spese, manutenzioni e promemoria

- Le spese sono associate a veicolo, utente e categoria.
- Le categorie possono essere predefinite o personalizzate.
- Le categorie personalizzate appartengono all'utente che le crea.
- Le categorie possono avere al massimo due livelli.
- Le manutenzioni registrano interventi già effettuati.
- Il tipo, la descrizione e la data dell'intervento sono obbligatori.
- Il chilometraggio e il costo dell'intervento sono facoltativi.
- Le manutenzioni possono contenere una scadenza temporale, chilometrica, entrambe oppure nessuna.
- Le scadenze delle manutenzioni non generano automaticamente promemoria.
- I promemoria sono entità separate e vengono creati esplicitamente.
- I promemoria possono avere una scadenza temporale, chilometrica o entrambe.
- Ogni promemoria deve avere almeno una scadenza.
- Gli stati dei promemoria sono `ATTIVO`, `COMPLETATO` e `ARCHIVIATO`.
- Il titolo dei promemoria è obbligatorio; la descrizione è facoltativa.
- Il proprietario può gestire tutti i promemoria del veicolo.
- Il collaboratore può modificare ed eliminare soltanto i promemoria di cui è autore.
- Il chilometraggio di scadenza, se specificato, non può essere negativo.

### 6.5 Precisione numerica

- Importi di rifornimenti e spese: due cifre decimali.
- Costi delle manutenzioni: due cifre decimali.
- Quantità dei rifornimenti: tre cifre decimali.
- Prezzi unitari: quattro cifre decimali.
- Chilometraggio precedente: tre cifre decimali.
- Gli importi, le quantità e i prezzi unitari non possono essere negativi.
- Il chilometraggio delle manutenzioni e il prossimo chilometraggio sono interi.

### 6.6 Integrità referenziale

- L'eliminazione di un veicolo elimina i dati dipendenti previsti dal modello.
- L'eliminazione di un utente proprietario di veicoli viene impedita.
- L'eliminazione di un utente autore di registrazioni viene impedita finché esistono dati associati.
- L'eliminazione di una condivisione non elimina i dati del veicolo.
- L'eliminazione di una categoria viene impedita se presenta sottocategorie o spese associate.
- L'eliminazione di un'alimentazione viene impedita se è utilizzata da un veicolo o da un rifornimento.

## 7. Aspetti ancora da definire

Restano da approfondire:

- La tecnologia per un eventuale processo periodico dedicato alla pulizia delle condivisioni.
- L'elenco iniziale delle alimentazioni e delle relative unità di misura.
- Le regole complete per la correzione dei chilometraggi.
- Le regole di gestione e notifica delle scadenze chilometriche delle manutenzioni.
- Le modalità di gestione delle notifiche e dei promemoria.
- La procedura di cancellazione di un account utente.

Questi aspetti non modificano le decisioni già adottate, salvo successive revisioni progettuali.

## 8. Stato dell'implementazione

### 8.1 Modelli ORM

Sono state implementate le seguenti entità:

1. UTENTE
2. VEICOLO
3. CONDIVISIONE
4. ALIMENTAZIONE
5. VEICOLO_ALIMENTAZIONE
6. RIFORNIMENTO
7. CATEGORIA_SPESA
8. SPESA
9. MANUTENZIONE
10. PROMEMORIA
11. SESSIONE

I modelli sono organizzati nella directory:

`backend/app/models/`

Sono stati definiti attributi, tipi di dato, nullabilità, chiavi primarie, chiavi esterne, vincoli e relazioni ORM.

### 8.2 Verifiche ORM

Sono state completate verifiche relative a:

- Caricamento dei modelli.
- Configurazione dei mapper SQLAlchemy.
- Chiavi primarie e vincoli UNIQUE.
- Vincoli CHECK.
- Nullabilità delle colonne.
- Tipi numerici e precisioni.
- Chiavi esterne e regole di cancellazione.
- Valori predefiniti e comportamenti di aggiornamento.

### 8.3 Migrazioni Alembic

Alembic è configurato per utilizzare i metadati dei modelli SQLAlchemy.

La cronologia delle migrazioni attualmente presente è:

| Revisione | Descrizione |
|---|---|
| `7bfc4855ccda` | Schema iniziale |
| `15ff6e585e0b` | Aggiunta proprietario alle categorie |
| `1dac9c7d0b7a` | Aggiornamento vincolo UNIQUE categorie |
| `4d3adddf24f2` | Descrizione spesa nullable |
| `4277724c6cec` | Aggiornamento collation nome categoria |
| `f60067209394` | Aggiunta sessioni utente |
| `8043eca604d2` | Aggiunta prossimo chilometraggio alle manutenzioni |
| `651b0633c7e8` | Aggiunta vincolo chilometraggio non negativo ai promemoria |

La revisione corrente del database è:

`651b0633c7e8 (head)`

La verifica Alembic ha restituito:

`No new upgrade operations detected.`

Questo risultato conferma che Alembic non rileva differenze tra i metadati ORM e lo schema MariaDB.

### 8.4 Verifica del database

La struttura delle tabelle è stata verificata attraverso MariaDB.

Sono state controllate direttamente le definizioni delle tabelle, le colonne, le chiavi primarie, le chiavi esterne, i vincoli e gli indici.

Per la tabella MANUTENZIONE è stata verificata la presenza della colonna `prossimo_chilometraggio`, di tipo INTEGER e nullable.

Per la tabella PROMEMORIA è stata verificata la presenza del vincolo `ck_promemoria_chilometraggio_non_negativo`, che impedisce l'inserimento di valori negativi nel campo `chilometraggio_scadenza`, consentendo invece valori NULL.

Le migrazioni relative a entrambe le modifiche sono state applicate correttamente.

La verifica globale dei modelli e dello schema è stata completata con `alembic check`, che non ha rilevato nuove operazioni di migrazione.

### 8.5 Test

Il backend dispone di test automatici per autenticazione, rifornimenti, categorie di spesa, spese, veicoli, condivisioni e manutenzioni.

L'ultima esecuzione completa della suite, prima dell'implementazione del modulo Promemoria, ha restituito:

`382 passed, 1 warning`

Il warning riguarda una deprecazione relativa all'utilizzo di `httpx` con `starlette.testclient` e non ha impedito il superamento dei test.

### 8.6 Attività successive

Le attività successive comprendono:

1. Completamento dell'implementazione del modulo Promemoria.
2. Aggiornamento della documentazione del modello dati e delle API in seguito all'implementazione.
3. Implementazione delle statistiche.
4. Progettazione e implementazione della sincronizzazione con Android.
5. Aggiornamento continuo della documentazione.
6. Estensione dei test automatici.

La documentazione deve essere aggiornata insieme alle modifiche del modello ORM, delle migrazioni e del backend.

**Stato del documento:** aggiornato al 21 dicembre 2026