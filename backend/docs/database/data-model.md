# Modello dei dati – CarbuLog

**Percorso:** `backend/docs/database/data-model.md`  
**Stato:** modello dati definito, modelli ORM implementati e verificati, migrazione iniziale generata e applicata. Schema MariaDB verificato tramite ispezione delle dieci tabelle e confronto Alembic (`No new upgrade operations detected`).
**Database previsto:** MariaDB  
**ORM:** SQLAlchemy 2  
**Gestione delle migrazioni:** Alembic

---

## 1. Introduzione

Questo documento descrive il modello dei dati dell'applicazione CarbuLog.

Il modello definisce le entità principali, i relativi attributi, le relazioni tra le tabelle e i vincoli necessari per garantire la coerenza delle informazioni.

Il database è progettato per gestire:

- Gli account degli utenti.
- I veicoli registrati dagli utenti.
- La condivisione dei veicoli con altri utenti.
- I diversi tipi di alimentazione dei veicoli.
- I rifornimenti e le ricariche.
- Le spese relative ai veicoli.
- Le categorie delle spese.
- Gli interventi di manutenzione.
- I promemoria.

L'applicazione Android non comunica direttamente con MariaDB. Tutte le operazioni sul database vengono gestite dal backend attraverso API REST.

## 2. Entità del database

### 2.1 UTENTE

Contiene le informazioni degli utenti registrati a CarbuLog.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| id_utente | INT | PK | Identificativo univoco dell'utente |
| nome | VARCHAR | NOT NULL | Nome dell'utente |
| email | VARCHAR | UNIQUE, NOT NULL | Indirizzo email |
| password_hash | VARCHAR | NOT NULL | Hash della password |
| data_creazione | DATETIME | NOT NULL | Data di creazione dell'account |

La password non viene mai memorizzata in chiaro. Nel database viene conservato esclusivamente il relativo hash, generato utilizzando un algoritmo sicuro.

L'indirizzo email deve essere univoco.

Il campo `data_creazione` viene valorizzato automaticamente dal database mediante un valore predefinito temporale (`CURRENT_TIMESTAMP`).

### 2.2 VEICOLO

Contiene i dati dei veicoli registrati dagli utenti.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| id_veicolo | INT | PK | Identificativo univoco del veicolo |
| proprietario_id | INT | FK, NOT NULL | Utente proprietario |
| nome_personalizzato | VARCHAR | NOT NULL | Nome assegnato al veicolo |
| marca | VARCHAR | NOT NULL | Marca del veicolo |
| modello | VARCHAR | NOT NULL | Modello del veicolo |
| targa | VARCHAR | NULL | Targa del veicolo |
| anno | INT | NULL | Anno di immatricolazione |
| chilometraggio | INT | NULL | Chilometraggio attuale |
| data_creazione | DATETIME | NOT NULL | Data di registrazione del veicolo |

Il proprietario viene identificato attraverso `proprietario_id`.

Un veicolo deve avere un proprietario e almeno un tipo di alimentazione associato.

I dati relativi a targa, anno e chilometraggio sono facoltativi.

Il proprietario non viene registrato nella tabella CONDIVISIONE: il suo ruolo deriva direttamente dalla relazione tra VEICOLO e UTENTE.

Il campo `data_creazione` viene valorizzato automaticamente dal database mediante un valore predefinito temporale (`CURRENT_TIMESTAMP`).

### 2.3 CONDIVISIONE

Gestisce la condivisione dei veicoli tra utenti diversi dal proprietario.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| id_condivisione | INT | PK | Identificativo della condivisione |
| utente_id | INT | FK, NOT NULL | Utente che riceve la condivisione |
| veicolo_id | INT | FK, NOT NULL | Veicolo condiviso |
| ruolo | VARCHAR | NOT NULL, DEFAULT ORM 'COLLABORATORE' | Ruolo assegnato |
| stato | VARCHAR | NOT NULL | Stato della condivisione |
| data_invito | DATETIME | NOT NULL | Data e ora di invio dell'invito |
| data_inizio | DATETIME | NULL | Data e ora di attivazione della collaborazione |
| data_fine | DATETIME | NULL | Data e ora di revoca della collaborazione |

Il sistema prevede esclusivamente il ruolo:

- `COLLABORATORE`

Il valore del ruolo è inoltre controllato da un vincolo CHECK che ammette esclusivamente `COLLABORATORE`.

Il valore predefinito `COLLABORATORE` viene applicato da SQLAlchemy a livello applicativo e non costituisce un default definito direttamente nel database.

Il proprietario del veicolo non viene inserito tra i collaboratori, poiché dispone già dei permessi completi attraverso la proprietà del veicolo.

La coppia di attributi `utente_id` e `veicolo_id` è soggetta al vincolo UNIQUE composto `uq_condivisione_utente_veicolo`. Può quindi esistere al massimo una riga per la stessa coppia finché tale riga non viene eliminata, indipendentemente dallo stato della condivisione.

**Permessi del proprietario:**

- Visualizzare il veicolo, i rifornimenti e le statistiche.
- Inserire, modificare ed eliminare qualsiasi rifornimento.
- Modificare i dati del veicolo.
- Eliminare il veicolo.
- Invitare collaboratori.
- Revocare le collaborazioni.

**Permessi del collaboratore:**

- Visualizzare il veicolo, i rifornimenti e le statistiche.
- Inserire nuovi rifornimenti.
- Modificare esclusivamente i propri rifornimenti.

Il collaboratore non può eliminare rifornimenti, modificare i dati del veicolo, eliminare il veicolo, invitare altri utenti o revocare collaborazioni.

I controlli dei permessi vengono applicati dal backend.

La revoca di una collaborazione deve impedire immediatamente all'utente interessato di eseguire ulteriori operazioni sul veicolo condiviso.

#### 2.3.1 Ciclo di vita della condivisione

Il campo `stato` ammette esclusivamente i seguenti valori:

- `IN_ATTESA`: l'invito è stato inviato dal proprietario, ma non è ancora stato accettato.
- `ATTIVA`: l'utente ha accettato l'invito e dispone dell'accesso al veicolo secondo i permessi del ruolo COLLABORATORE.
- `REVOCATA`: il proprietario ha revocato la collaborazione e l'accesso al veicolo è bloccato immediatamente.

Non sono previsti gli stati `RIFIUTATA` e `SCADUTA`.

**Significato delle date**

- `data_invito` registra il momento in cui il proprietario invia l'invito. È obbligatoria e non viene modificata in seguito all'accettazione.
- `data_inizio` rappresenta il momento in cui la collaborazione diventa effettivamente attiva. È `NULL` finché l'invito è `IN_ATTESA`.
- `data_fine` rappresenta il momento della revoca. È `NULL` negli stati `IN_ATTESA` e `ATTIVA`.

**Transizioni previste**

- La creazione di un invito genera una riga con stato `IN_ATTESA`, valorizza `data_invito` e lascia `data_inizio` e `data_fine` a `NULL`.
- L'accettazione dell'invito porta lo stato a `ATTIVA` e valorizza `data_inizio` con la data e l'ora dell'accettazione.
- La revoca di una collaborazione attiva porta lo stato a `REVOCATA` e valorizza `data_fine` con la data e l'ora della revoca.
- Una collaborazione `REVOCATA` può essere ripristinata soltanto entro 30 giorni dalla revoca, su iniziativa del proprietario.

**Annullamento degli inviti in attesa**

Il proprietario può annullare un invito ancora nello stato `IN_ATTESA`.

L'annullamento comporta l'eliminazione della relativa riga dalla tabella CONDIVISIONE.

Gli inviti `IN_ATTESA` scadono automaticamente dopo 30 giorni dalla data di invio, registrata in `data_invito`. Alla scadenza, la riga viene eliminata.

Un invito annullato o scaduto non può più essere accettato.

Dopo l'eliminazione della riga, il proprietario può inviare un nuovo invito allo stesso utente per lo stesso veicolo. Il nuovo invito genera una nuova riga con una nuova `data_invito` e stato `IN_ATTESA`.

**Periodo di ripristino di 30 giorni**

Dalla data e ora della revoca decorre un periodo di 30 giorni durante il quale il proprietario può ripristinare la collaborazione.

Il ripristino:

- Riutilizza la stessa riga della tabella CONDIVISIONE.
- Non crea una nuova riga.
- Imposta `stato` a `ATTIVA`.
- Aggiorna `data_inizio` alla data e all'ora del ripristino.
- Azzera `data_fine`, impostandola a `NULL`.
- Conserva la `data_invito` originaria.

Le date dei periodi precedenti non vengono conservate: non è previsto uno storico delle attivazioni e delle revoche.

**Scadenza delle collaborazioni revocate**

Se una collaborazione non viene ripristinata entro 30 giorni dalla revoca:

- La riga corrispondente nella tabella CONDIVISIONE viene eliminata definitivamente.
- L'eliminazione riguarda esclusivamente la relazione di condivisione.
- Nessun dato relativo al veicolo viene eliminato.

**Pulizia automatica delle condivisioni**

Il backend dovrà eseguire un processo periodico automatico che elimini:

- Gli inviti `IN_ATTESA` inviati da oltre 30 giorni.
- Le collaborazioni `REVOCATA` da oltre 30 giorni.

La tecnologia utilizzata per questo processo sarà definita in fase di implementazione.

**Nuovo invito dopo la scadenza o l'annullamento**

Dopo l'eliminazione di una riga `IN_ATTESA` o `REVOCATA`, un eventuale nuovo invito alla stessa coppia utente-veicolo crea una nuova riga:

- Viene assegnato il ruolo `COLLABORATORE`.
- Lo stato iniziale è `IN_ATTESA`.
- Viene registrata una nuova `data_invito`.
- `data_inizio` e `data_fine` rimangono `NULL`.

**Conservazione dei dati**

L'annullamento, la scadenza o la revoca di una condivisione e la successiva eliminazione della relativa riga non comportano l'eliminazione dei dati registrati sul veicolo.

Rimangono invariati:

- I rifornimenti e le ricariche.
- Le spese.
- Gli interventi di manutenzione.
- I promemoria.
- Le statistiche del veicolo.

I dati rimangono associati al veicolo e continuano a essere disponibili al proprietario e agli altri utenti che dispongono di un'autorizzazione valida.

La cancellazione di una condivisione è distinta dalla cancellazione di un account utente. Quest'ultima richiede una gestione separata.

**Vincoli relativi alle condivisioni**

- Un utente non può essere contemporaneamente proprietario e collaboratore dello stesso veicolo.
- Deve esistere al massimo una riga CONDIVISIONE per ogni coppia `utente_id` e `veicolo_id`, indipendentemente dallo stato.
- Il ruolo deve essere esclusivamente `COLLABORATORE`.
- Lo stato deve essere esclusivamente `IN_ATTESA`, `ATTIVA` o `REVOCATA`.
- `data_invito` è obbligatoria.
- `data_inizio` è `NULL` per gli inviti `IN_ATTESA` e viene valorizzata all'attivazione.
- `data_fine` è valorizzata alla revoca e torna `NULL` in caso di ripristino.
- Una collaborazione `REVOCATA` può essere ripristinata entro 30 giorni, riutilizzando la stessa riga.
- Gli inviti `IN_ATTESA` possono essere annullati dal proprietario e scadono automaticamente dopo 30 giorni.
- Le righe `IN_ATTESA` scadute e quelle `REVOCATA` da oltre 30 giorni vengono eliminate automaticamente.
- Dopo l'eliminazione di una riga è possibile creare un nuovo invito per la stessa coppia utente-veicolo.
- L'eliminazione della condivisione non deve comportare l'eliminazione dei dati del veicolo.

### 2.4 ALIMENTAZIONE

Contiene le tipologie di alimentazione supportate dall'applicazione.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| id_alimentazione | INT | PK | Identificativo dell'alimentazione |
| nome | VARCHAR | UNIQUE, NOT NULL | Nome dell'alimentazione |
| unita_predefinita | VARCHAR | NOT NULL | Unità di misura predefinita |

Questa tabella permette di gestire differenti tipologie di alimentazione senza dover modificare la struttura del database per ogni nuova tipologia.

L'unità di misura predefinita viene utilizzata come riferimento per la quantità registrata nei rifornimenti.

Il valore `ELETTRICO` identifica convenzionalmente l'alimentazione elettrica. Questo valore viene utilizzato dal backend per distinguere le ricariche elettriche dai rifornimenti di carburante e applicare le relative regole di validazione.

### 2.5 VEICOLO_ALIMENTAZIONE

Tabella di collegamento che realizza la relazione molti-a-molti tra VEICOLO e ALIMENTAZIONE.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| veicolo_id | INT | PK, FK | Identificativo del veicolo |
| alimentazione_id | INT | PK, FK | Identificativo dell'alimentazione |

La chiave primaria è composta da entrambi gli attributi.

Questa struttura permette di associare più tipologie di alimentazione allo stesso veicolo.

Ogni veicolo deve avere almeno una tipologia di alimentazione associata. Questa condizione deve essere garantita dal backend, poiché la sola presenza della tabella di collegamento non assicura automaticamente che ogni veicolo abbia almeno una riga associata.

### 2.6 RIFORNIMENTO

Contiene le informazioni relative ai rifornimenti di carburante e alle ricariche elettriche.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| id_rifornimento | INT | PK | Identificativo del rifornimento |
| veicolo_id | INT | FK, NOT NULL | Veicolo interessato |
| created_by | INT | FK, NOT NULL | Utente che ha registrato il rifornimento |
| data_ora | DATETIME | NOT NULL | Data e ora dell'operazione |
| tipo_alimentazione | INT | FK, NOT NULL | Identificativo della tipologia di alimentazione |
| importo_totale | DECIMAL(12,2) | NOT NULL, CHECK >= 0 | Importo effettivamente pagato |
| quantita | DECIMAL(12,3) | NULL, CHECK >= 0 | Quantità acquistata o erogata |
| unita_misura | VARCHAR | NULL | Unità di misura della quantità |
| prezzo_unitario | DECIMAL(12,4) | NULL, CHECK >= 0 | Prezzo per unità |
| chilometraggio | INT | NOT NULL | Chilometraggio del veicolo |
| km_ultimo_rifornimento | DECIMAL(12,3) | NULL | Chilometraggio del precedente rifornimento |
| completamento | VARCHAR | NOT NULL, CHECK | Stato del rifornimento o della ricarica |
| metodo_pagamento | VARCHAR | NULL, CHECK | Metodo di pagamento |
| distributore | VARCHAR | NULL | Distributore o operatore |
| indirizzo | VARCHAR | NULL | Indirizzo del luogo dell'operazione |
| identificativo_colonnina | VARCHAR | NULL | Identificativo della colonnina |
| tipo_ricarica | VARCHAR | NULL, CHECK | Tipologia di ricarica |
| note | TEXT | NULL | Annotazioni aggiuntive |
| created_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Data di creazione del record |
| updated_at | DATETIME | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Data dell'ultima modifica |

#### 2.6.1 Importo e quantità

`importo_totale` rappresenta l'importo effettivamente pagato e deve essere sempre registrato, sia per i rifornimenti di carburante sia per le ricariche elettriche.

La quantità e il prezzo unitario sono gestiti in modo condizionale:

- Per i carburanti non elettrici, la quantità è obbligatoria secondo le regole applicative.
- Per l'energia elettrica, la quantità in kWh è facoltativa.
- Il prezzo unitario è facoltativo.
- È possibile registrare una ricarica elettrica indicando soltanto l'importo totale.
- L'unità di misura deve essere coerente con il tipo di alimentazione: ad esempio L per i carburanti liquidi, kg per i carburanti misurati in massa e kWh per l'energia elettrica.

A livello di database, `quantita`, `unita_misura` e `prezzo_unitario` sono colonne nullable. L'obbligatorietà condizionale della quantità e la coerenza dell'unità di misura vengono verificate dal backend.

Le precisioni numeriche concordate sono:

| Campo | Tipo | Precisione |
|---|---|---|
| Quantità | DECIMAL(12,3) | 3 cifre decimali |
| Prezzo unitario | DECIMAL(12,4) | 4 cifre decimali |
| Importo totale | DECIMAL(12,2) | 2 cifre decimali |
| Chilometraggio precedente | DECIMAL(12,3) | 3 cifre decimali |

Quando quantità e prezzo unitario sono disponibili, l'applicazione può proporre il calcolo:

`importo = quantità × prezzo unitario`

Il risultato deve rimanere modificabile dall'utente.

Il calcolo non è obbligatorio, perché il prezzo effettivamente pagato può comprendere componenti aggiuntive, tariffe fisse o altre condizioni non proporzionali alla quantità.

#### 2.6.2 Chilometraggio

Il chilometraggio del veicolo al momento dell'operazione è obbligatorio.

Il chilometraggio del precedente rifornimento è facoltativo.

L'applicazione può calcolare la distanza percorsa:

`km percorsi = chilometraggio attuale − km precedente`

Il risultato del calcolo può essere modificato dall'utente.

Al primo rifornimento non è necessario indicare il chilometraggio precedente.

I controlli di coerenza tra i chilometraggi saranno applicati dal backend. La gestione delle eventuali correzioni di valori precedenti dovrà essere definita separatamente.

#### 2.6.3 Stato di completamento

Il campo `completamento` ammette esclusivamente i seguenti valori:

- `COMPLETO`
- `PARZIALE`
- `NON_SPECIFICATO`

Lo stato è comune sia ai rifornimenti di carburante sia alle ricariche elettriche.

Un vincolo CHECK del database impedisce l'inserimento di valori diversi da quelli ammessi.

#### 2.6.4 Metodo di pagamento

Il campo `metodo_pagamento` è facoltativo e può assumere i seguenti valori:

- `CONTANTI`
- `CARTA`
- `APP`
- `ALTRO`
- `NON_SPECIFICATO`

Un vincolo CHECK del database consente esclusivamente questi valori oppure `NULL`.

#### 2.6.5 Tipologia di ricarica elettrica

Il campo `tipo_ricarica` è nullable e viene utilizzato per distinguere la modalità di ricarica elettrica.

I valori ammessi sono:

- `CASA`
- `COLONNINA`
- `NULL`

Per le alimentazioni non elettriche il campo deve obbligatoriamente rimanere `NULL`.

Per l'alimentazione elettrica, identificata convenzionalmente dal valore `ELETTRICO` nella tabella ALIMENTAZIONE, il campo può assumere uno dei due valori previsti oppure rimanere `NULL`.

Il backend verifica la coerenza tra `tipo_alimentazione` e `tipo_ricarica`.

Il vincolo CHECK presente nel modello ORM controlla soltanto che il valore sia `CASA`, `COLONNINA` oppure `NULL`. Non può verificare autonomamente il contenuto di un'altra tabella; il controllo relativo alla tipologia di alimentazione viene quindi eseguito dal backend.

#### 2.6.6 Distributore e posizione

Il nome del distributore o dell'operatore è facoltativo.

Non è prevista una rubrica nazionale contenente tutti i distributori. L'applicazione potrà utilizzare i nomi già inseriti per fornire suggerimenti durante la compilazione.

L'indirizzo è facoltativo.

Non è prevista la memorizzazione delle coordinate GPS del rifornimento.

#### 2.6.7 Identificativo della colonnina

L'identificativo della colonnina è facoltativo e viene utilizzato quando disponibile, soprattutto per le ricariche elettriche presso infrastrutture pubbliche.

#### 2.6.8 Vincoli di integrità

Il modello ORM definisce i seguenti vincoli CHECK:

| Vincolo | Condizione |
|---|---|
| `ck_rifornimento_completamento` | `completamento IN ('COMPLETO', 'PARZIALE', 'NON_SPECIFICATO')` |
| `ck_rifornimento_metodo_pagamento` | `metodo_pagamento IS NULL OR metodo_pagamento IN ('CONTANTI', 'CARTA', 'APP', 'ALTRO', 'NON_SPECIFICATO')` |
| `ck_rifornimento_tipo_ricarica` | `tipo_ricarica IS NULL OR tipo_ricarica IN ('CASA', 'COLONNINA')` |
| `ck_rifornimento_importo_non_negativo` | `importo_totale >= 0` |
| `ck_rifornimento_quantita_non_negativa` | `quantita IS NULL OR quantita >= 0` |
| `ck_rifornimento_prezzo_unitario_non_negativo` | `prezzo_unitario IS NULL OR prezzo_unitario >= 0` |

Questi vincoli vengono applicati dal database e impediscono l'inserimento di valori non ammessi o negativi nei campi interessati.

I controlli che dipendono da più attributi, come la coerenza tra alimentazione, quantità, unità di misura e tipologia di ricarica, vengono invece applicati dal backend.

#### 2.6.9 Gestione delle modifiche

Non viene mantenuto uno storico dettagliato delle modifiche ai rifornimenti.

Il database conserva soltanto:

- `created_at`: data di creazione del record, valorizzata automaticamente dal database mediante `CURRENT_TIMESTAMP`.
- `updated_at`: data dell'ultima modifica, inizializzata automaticamente dal database mediante `CURRENT_TIMESTAMP`.

Nel modello ORM SQLAlchemy, `updated_at` utilizza inoltre l'opzione `onupdate=func.now()`.

L'opzione `onupdate` viene applicata da SQLAlchemy quando il record viene modificato attraverso l'ORM. Non costituisce un trigger automatico MariaDB e non garantisce l'aggiornamento del campo in caso di modifiche effettuate direttamente sul database o tramite altri strumenti.

Non viene implementata una tabella AUDIT_LOG.

### 2.7 CATEGORIA_SPESA

Contiene le categorie utilizzate per classificare le spese dei veicoli.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| id_categoria | INT | PK | Identificativo della categoria |
| categoria_padre_id | INT | FK, NULL, ON DELETE RESTRICT | Categoria superiore |
| nome | VARCHAR | NOT NULL | Nome della categoria |
| descrizione | VARCHAR | NULL | Descrizione della categoria |

La relazione ricorsiva tramite `categoria_padre_id` permette di creare una struttura gerarchica.

Il sistema prevede al massimo due livelli:

- **Categoria principale:** non possiede una categoria superiore e ha `categoria_padre_id = NULL`.
- **Sottocategoria:** appartiene a una categoria principale e contiene il relativo identificativo in `categoria_padre_id`.

Non sono ammesse sottocategorie di altre sottocategorie. Il controllo della profondità massima viene effettuato dal backend, poiché un vincolo CHECK del database non può verificare direttamente la gerarchia di altre righe.

#### 2.7.1 Unicità dei nomi

I nomi delle categorie devono essere univoci all'interno dello stesso livello gerarchico e dello stesso genitore.

Il modello ORM definisce il vincolo UNIQUE composto:

`uq_categoria_spesa_padre_nome`

Il vincolo è applicato agli attributi:

- `categoria_padre_id`
- `nome`

In questo modo, due sottocategorie appartenenti alla stessa categoria principale non possono avere lo stesso nome. È invece possibile utilizzare lo stesso nome per sottocategorie appartenenti a categorie principali differenti.

Per le categorie principali, `categoria_padre_id` assume valore `NULL`. MariaDB consente più valori `NULL` all'interno di un vincolo UNIQUE composto; pertanto, il vincolo non garantisce da solo l'unicità dei nomi delle categorie principali.

Il backend deve quindi verificare anche che non esistano già categorie principali con lo stesso nome.

#### 2.7.2 Eliminazione delle categorie

La relazione ricorsiva tra una categoria e le sue eventuali sottocategorie utilizza `ON DELETE RESTRICT`.

Anche la relazione tra CATEGORIA_SPESA e SPESA utilizza `ON DELETE RESTRICT`.

Di conseguenza:

- Una categoria principale non può essere eliminata finché contiene sottocategorie.
- Una categoria non può essere eliminata finché è utilizzata da una o più spese.

Questi vincoli impediscono la cancellazione di categorie ancora referenziate.

### 2.8 SPESA

Contiene le spese sostenute per i veicoli.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| id_spesa | INT | PK | Identificativo della spesa |
| veicolo_id | INT | FK, NOT NULL, ON DELETE CASCADE | Veicolo interessato |
| utente_id | INT | FK, NOT NULL, ON DELETE RESTRICT | Utente che registra la spesa |
| categoria_id | INT | FK, NOT NULL, ON DELETE RESTRICT | Categoria della spesa |
| importo | DECIMAL(12,2) | NOT NULL, CHECK >= 0 | Importo della spesa |
| data_spesa | DATE | NOT NULL | Data della spesa |
| descrizione | VARCHAR | NULL | Descrizione della spesa |

Ogni spesa è associata a un veicolo, a un utente e a una categoria.

L'importo viene memorizzato con due cifre decimali, adeguate alla registrazione degli importi in euro.

Il modello ORM definisce il vincolo CHECK `ck_spesa_importo_non_negativo`, che impedisce l'inserimento di importi inferiori a zero.

#### 2.8.1 Vincoli di cancellazione

Le relazioni con le altre entità prevedono le seguenti regole:

- L'eliminazione di un veicolo comporta l'eliminazione delle spese a esso associate (`ON DELETE CASCADE`).
- L'eliminazione di un utente che ha registrato delle spese viene impedita finché tali registrazioni esistono (`ON DELETE RESTRICT`).
- L'eliminazione di una categoria viene impedita finché è utilizzata da una o più spese (`ON DELETE RESTRICT`).

Queste regole preservano l'integrità referenziale dei dati.

### 2.9 MANUTENZIONE

Contiene gli interventi di manutenzione effettuati sui veicoli.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| id_manutenzione | INT | PK | Identificativo della manutenzione |
| veicolo_id | INT | FK, NOT NULL, ON DELETE CASCADE | Veicolo interessato |
| utente_id | INT | FK, NOT NULL, ON DELETE RESTRICT | Utente che registra l'intervento |
| tipo | VARCHAR | NULL | Tipologia dell'intervento |
| descrizione | VARCHAR | NULL | Descrizione dell'intervento |
| data_intervento | DATE | NULL | Data dell'intervento |
| chilometraggio | INT | NULL | Chilometraggio al momento dell'intervento |
| costo | DECIMAL(12,2) | NULL, CHECK >= 0 | Costo dell'intervento |
| prossima_scadenza | DATE | NULL | Data della prossima scadenza |

Questa entità consente di registrare gli interventi di manutenzione associati a ciascun veicolo.

Il costo viene memorizzato con due cifre decimali. Se valorizzato, deve essere maggiore o uguale a zero. Il modello ORM definisce il vincolo CHECK `ck_manutenzione_costo_non_negativo`, che impedisce l'inserimento di costi negativi.

#### 2.9.1 Vincoli di cancellazione

Le relazioni con le altre entità prevedono le seguenti regole:

- L'eliminazione di un veicolo comporta l'eliminazione degli interventi di manutenzione a esso associati (`ON DELETE CASCADE`).
- L'eliminazione di un utente che ha registrato interventi viene impedita finché tali registrazioni esistono (`ON DELETE RESTRICT`).

La gestione di eventuali scadenze basate sul chilometraggio, oltre che sulla data, dovrà essere approfondita in una fase successiva.

### 2.10 PROMEMORIA

Contiene i promemoria associati ai veicoli.

| Attributo | Tipo logico | Vincoli | Descrizione |
|---|---|---|---|
| id_promemoria | INT | PK | Identificativo del promemoria |
| veicolo_id | INT | FK, NOT NULL, ON DELETE CASCADE | Veicolo interessato |
| utente_id | INT | FK, NOT NULL, ON DELETE RESTRICT | Utente che crea il promemoria |
| descrizione | VARCHAR | NULL | Descrizione del promemoria |
| data_scadenza | DATE | NULL | Scadenza basata sulla data |
| chilometraggio_scadenza | INT | NULL | Scadenza basata sul chilometraggio |
| stato | VARCHAR | NOT NULL, CHECK | Stato del promemoria |

Un promemoria può avere una scadenza temporale, una scadenza basata sul chilometraggio oppure entrambe.

Almeno una tra `data_scadenza` e `chilometraggio_scadenza` deve essere valorizzata. Il modello ORM definisce il vincolo CHECK `ck_promemoria_almeno_una_scadenza`, che impedisce la creazione di promemoria privi di entrambe le scadenze.

Il campo `stato` ammette esclusivamente i seguenti valori:

- `ATTIVO`: promemoria ancora da completare.
- `COMPLETATO`: attività associata al promemoria completata.
- `ARCHIVIATO`: promemoria archiviato.

Il modello ORM definisce il vincolo CHECK `ck_promemoria_stato` per limitare il campo ai valori ammessi.

#### 2.10.1 Vincoli di cancellazione

Le relazioni con le altre entità prevedono le seguenti regole:

- L'eliminazione di un veicolo comporta l'eliminazione dei promemoria a esso associati (`ON DELETE CASCADE`).
- L'eliminazione di un utente che ha creato promemoria viene impedita finché tali registrazioni esistono (`ON DELETE RESTRICT`).

## 3. Relazioni tra le entità

Le relazioni principali del database sono:

| Entità principale | Entità correlata | Cardinalità | Descrizione |
|---|---|---|---|
| UTENTE | VEICOLO | 1:N | Un utente può possedere più veicoli |
| UTENTE | CONDIVISIONE | 1:N | Un utente può ricevere più condivisioni |
| VEICOLO | CONDIVISIONE | 1:N | Un veicolo può essere condiviso con più utenti |
| VEICOLO | VEICOLO_ALIMENTAZIONE | 1:N | Un veicolo può utilizzare più alimentazioni |
| ALIMENTAZIONE | VEICOLO_ALIMENTAZIONE | 1:N | Un'alimentazione può essere associata a più veicoli |
| VEICOLO | RIFORNIMENTO | 1:N | Un veicolo può avere più rifornimenti |
| UTENTE | RIFORNIMENTO | 1:N | Un utente può registrare più rifornimenti |
| ALIMENTAZIONE | RIFORNIMENTO | 1:N | Un'alimentazione può identificare più rifornimenti |
| VEICOLO | SPESA | 1:N | Un veicolo può avere più spese |
| UTENTE | SPESA | 1:N | Un utente può registrare più spese |
| CATEGORIA_SPESA | SPESA | 1:N | Una categoria può classificare più spese |
| CATEGORIA_SPESA | CATEGORIA_SPESA | 1:N | Una categoria può contenere più sottocategorie |
| VEICOLO | MANUTENZIONE | 1:N | Un veicolo può avere più interventi |
| UTENTE | MANUTENZIONE | 1:N | Un utente può registrare più interventi |
| VEICOLO | PROMEMORIA | 1:N | Un veicolo può avere più promemoria |
| UTENTE | PROMEMORIA | 1:N | Un utente può creare più promemoria |

La relazione tra UTENTE e VEICOLO per la condivisione è di tipo molti-a-molti ed è realizzata attraverso la tabella CONDIVISIONE.

La relazione tra VEICOLO e ALIMENTAZIONE è anch'essa di tipo molti-a-molti ed è realizzata attraverso VEICOLO_ALIMENTAZIONE.

## 4. Diagramma ER

Il seguente diagramma rappresenta il modello aggiornato del database CarbuLog. Sono stati esclusi il ruolo `LETTORE` e l'entità `AUDIT_LOG`, non più previsti dal progetto.

Il diagramma rappresenta le entità, i principali attributi, le chiavi primarie (PK), le chiavi esterne (FK), i vincoli di unicità (UK) e le relazioni tra le entità.

```mermaid
erDiagram
    UTENTE {
        int id_utente PK
        string nome
        string email UK
        string password_hash
        datetime data_creazione
    }

    VEICOLO {
        int id_veicolo PK
        int proprietario_id FK
        string nome_personalizzato
        string marca
        string modello
        string targa "NULL"
        int anno "NULL"
        int chilometraggio "NULL"
        datetime data_creazione
    }

    CONDIVISIONE {
        int id_condivisione PK
        int utente_id FK
        int veicolo_id FK
        string ruolo "COLLABORATORE"
        string stato
        datetime data_invito
        datetime data_inizio "NULL"
        datetime data_fine "NULL"
    }

    ALIMENTAZIONE {
        int id_alimentazione PK
        string nome UK
        string unita_predefinita
    }

    VEICOLO_ALIMENTAZIONE {
        int veicolo_id PK, FK
        int alimentazione_id PK, FK
    }

    RIFORNIMENTO {
        int id_rifornimento PK
        int veicolo_id FK
        int created_by FK
        datetime data_ora
        int tipo_alimentazione FK
        decimal importo_totale
        decimal quantita "NULL"
        string unita_misura "NULL"
        decimal prezzo_unitario "NULL"
        int chilometraggio
        decimal km_ultimo_rifornimento "NULL"
        string completamento
        string metodo_pagamento "NULL"
        string distributore "NULL"
        string indirizzo "NULL"
        string identificativo_colonnina "NULL"
        string tipo_ricarica "NULL"
        text note "NULL"
        datetime created_at
        datetime updated_at
    }

    CATEGORIA_SPESA {
        int id_categoria PK
        int categoria_padre_id FK "NULL"
        string nome
        string descrizione "NULL"
    }

    SPESA {
        int id_spesa PK
        int veicolo_id FK
        int utente_id FK
        int categoria_id FK
        decimal importo
        date data_spesa
        string descrizione "NULL"
    }

    MANUTENZIONE {
        int id_manutenzione PK
        int veicolo_id FK
        int utente_id FK
        string tipo "NULL"
        string descrizione "NULL"
        date data_intervento "NULL"
        int chilometraggio "NULL"
        decimal costo "NULL"
        date prossima_scadenza "NULL"
    }

    PROMEMORIA {
        int id_promemoria PK
        int veicolo_id FK
        int utente_id FK
        string descrizione "NULL"
        date data_scadenza "NULL"
        int chilometraggio_scadenza "NULL"
        string stato
    }

    UTENTE ||--o{ VEICOLO : Possiede
    UTENTE ||--o{ CONDIVISIONE : Riceve
    VEICOLO ||--o{ CONDIVISIONE : Condivide

    VEICOLO ||--|{ VEICOLO_ALIMENTAZIONE : Utilizza
    ALIMENTAZIONE ||--o{ VEICOLO_ALIMENTAZIONE : Definisce

    VEICOLO ||--o{ RIFORNIMENTO : Riceve
    UTENTE ||--o{ RIFORNIMENTO : Inserisce
    ALIMENTAZIONE ||--o{ RIFORNIMENTO : Identifica

    VEICOLO ||--o{ SPESA : Sostiene
    UTENTE ||--o{ SPESA : Registra
    CATEGORIA_SPESA ||--o{ SPESA : Classifica
    CATEGORIA_SPESA o|--o{ CATEGORIA_SPESA : Gerarchia

    VEICOLO ||--o{ MANUTENZIONE : Richiede
    UTENTE ||--o{ MANUTENZIONE : Registra

    VEICOLO ||--o{ PROMEMORIA : Riguarda
    UTENTE ||--o{ PROMEMORIA : Crea
```

### 4.1 Note sulle relazioni e sui vincoli

**UTENTE – VEICOLO**

Ogni veicolo appartiene a un unico proprietario, identificato dall'attributo `proprietario_id`. Un utente può possedere più veicoli.

**UTENTE – CONDIVISIONE – VEICOLO**

La tabella CONDIVISIONE realizza la relazione tra gli utenti e i veicoli condivisi. Ogni condivisione riguarda un solo utente e un solo veicolo.

Il ruolo previsto è esclusivamente `COLLABORATORE`. Lo stato della condivisione può assumere i valori `IN_ATTESA`, `ATTIVA` e `REVOCATA`.

La coppia `utente_id` e `veicolo_id` è univoca: può esistere al massimo una riga di condivisione per la stessa coppia di utenti e veicoli.

Il ciclo di vita delle condivisioni, descritto nella sezione 2.3.1, è gestito attraverso gli attributi `stato`, `data_invito`, `data_inizio` e `data_fine`. Non richiede l'introduzione di nuove entità o relazioni nel diagramma ER.

**VEICOLO – VEICOLO_ALIMENTAZIONE – ALIMENTAZIONE**

La tabella VEICOLO_ALIMENTAZIONE realizza una relazione molti-a-molti tra VEICOLO e ALIMENTAZIONE. Ogni veicolo deve avere almeno un tipo di alimentazione associato; uno stesso tipo di alimentazione può essere utilizzato da più veicoli.

**VEICOLO – RIFORNIMENTO**

Ogni rifornimento appartiene a un solo veicolo ed è registrato da un utente. Il tipo di alimentazione utilizzato è identificato tramite una chiave esterna verso ALIMENTAZIONE.

L'entità RIFORNIMENTO comprende sia i rifornimenti di carburante sia le ricariche elettriche.

**CATEGORIA_SPESA**

La relazione ricorsiva tramite `categoria_padre_id` consente di organizzare le categorie in una gerarchia con un massimo di due livelli: categorie principali e relative sottocategorie.

**VEICOLO – SPESA, MANUTENZIONE E PROMEMORIA**

Ogni spesa, intervento di manutenzione e promemoria è associato a un solo veicolo e a un utente che ha registrato o creato il relativo elemento.

### 4.2 Regole di cancellazione

Le relazioni tra le entità prevedono le seguenti regole di integrità referenziale:

- L'eliminazione di un veicolo comporta l'eliminazione dei dati a esso associati nelle tabelle VEICOLO_ALIMENTAZIONE, CONDIVISIONE, RIFORNIMENTO, SPESA, MANUTENZIONE e PROMEMORIA (`ON DELETE CASCADE`).
- L'eliminazione di un utente proprietario di uno o più veicoli viene impedita (`ON DELETE RESTRICT`).
- L'eliminazione di un utente che ha registrato rifornimenti, spese, interventi di manutenzione o promemoria viene impedita finché esistono registrazioni a lui associate (`ON DELETE RESTRICT`).
- L'eliminazione di un utente comporta l'eliminazione delle sue righe in CONDIVISIONE (`ON DELETE CASCADE`).
- L'eliminazione di una categoria viene impedita se presenta sottocategorie o spese associate (`ON DELETE RESTRICT`).
- L'eliminazione di un tipo di alimentazione viene impedita se è utilizzato da un veicolo o da un rifornimento (`ON DELETE RESTRICT`).

L'eliminazione di una condivisione non comporta l'eliminazione del veicolo né dei relativi dati.

## 5. Vincoli di integrità e controlli applicativi

Il database e il backend collaborano per garantire la coerenza dei dati, il rispetto delle relazioni tra le entità e l'applicazione delle regole di accesso.

I controlli sono suddivisi tra vincoli implementati a livello di database e validazioni affidate al backend.

### 5.1 Vincoli implementati a livello di database

I modelli ORM definiscono i seguenti vincoli di integrità.

**Condivisioni**

- Il campo `ruolo` di CONDIVISIONE ammette esclusivamente il valore `COLLABORATORE`, attraverso il vincolo CHECK `ck_condivisione_ruolo`.
- Il campo `stato` ammette esclusivamente `IN_ATTESA`, `ATTIVA` e `REVOCATA`, attraverso il vincolo CHECK `ck_condivisione_stato`.
- Deve esistere al massimo una riga CONDIVISIONE per ogni coppia `utente_id` e `veicolo_id`, indipendentemente dallo stato. Il vincolo UNIQUE `uq_condivisione_utente_veicolo` garantisce questa condizione.

**Rifornimenti**

- Il campo `completamento` ammette esclusivamente `COMPLETO`, `PARZIALE` e `NON_SPECIFICATO`, attraverso il vincolo CHECK `ck_rifornimento_completamento`.
- Il campo `metodo_pagamento` può essere NULL oppure assumere uno dei valori `CONTANTI`, `CARTA`, `APP`, `ALTRO` e `NON_SPECIFICATO`, attraverso il vincolo CHECK `ck_rifornimento_metodo_pagamento`.
- Il campo `tipo_ricarica` può essere NULL oppure assumere uno dei valori `CASA` e `COLONNINA`, attraverso il vincolo CHECK `ck_rifornimento_tipo_ricarica`.
- `importo_totale` non può essere negativo, attraverso il vincolo CHECK `ck_rifornimento_importo_non_negativo`.
- `quantita`, quando valorizzata, non può essere negativa, attraverso il vincolo CHECK `ck_rifornimento_quantita_non_negativa`.
- `prezzo_unitario`, quando valorizzato, non può essere negativo, attraverso il vincolo CHECK `ck_rifornimento_prezzo_unitario_non_negativo`.

**Spese**

- L'importo di una spesa non può essere negativo, attraverso il vincolo CHECK `ck_spesa_importo_non_negativo`.

**Manutenzioni**

- Il costo di una manutenzione, quando valorizzato, non può essere negativo, attraverso il vincolo CHECK `ck_manutenzione_costo_non_negativo`.

**Promemoria**

- Il campo `stato` ammette esclusivamente `ATTIVO`, `COMPLETATO` e `ARCHIVIATO`, attraverso il vincolo CHECK `ck_promemoria_stato`.
- Ogni promemoria deve avere almeno una scadenza valorizzata tra `data_scadenza` e `chilometraggio_scadenza`, attraverso il vincolo CHECK `ck_promemoria_almeno_una_scadenza`.

**Categorie di spesa**

- Il vincolo UNIQUE `uq_categoria_spesa_padre_nome` garantisce l'unicità della combinazione tra `categoria_padre_id` e `nome`.

L'unicità delle categorie principali, per le quali `categoria_padre_id` è NULL, deve essere controllata anche dal backend. MariaDB consente infatti la presenza di più valori NULL in una colonna coinvolta in un vincolo UNIQUE composto.

**Integrità referenziale**

Le chiavi esterne garantiscono l'esistenza dei record collegati e applicano le regole di cancellazione definite nel modello:

- VEICOLO verso CONDIVISIONE, VEICOLO_ALIMENTAZIONE, RIFORNIMENTO, SPESA, MANUTENZIONE e PROMEMORIA: `ON DELETE CASCADE`.
- UTENTE verso VEICOLO: `ON DELETE RESTRICT`.
- UTENTE verso CONDIVISIONE: `ON DELETE CASCADE`.
- UTENTE verso RIFORNIMENTO, SPESA, MANUTENZIONE e PROMEMORIA: `ON DELETE RESTRICT`.
- CATEGORIA_SPESA verso le proprie sottocategorie e verso SPESA: `ON DELETE RESTRICT`.
- ALIMENTAZIONE verso VEICOLO_ALIMENTAZIONE e RIFORNIMENTO: `ON DELETE RESTRICT`.

### 5.2 Controlli affidati al backend

Alcune regole non possono essere garantite esclusivamente attraverso i vincoli delle singole colonne o delle chiavi esterne. Devono quindi essere verificate dal backend.

**Veicoli e alimentazioni**

1. Ogni veicolo deve essere associato a un proprietario esistente.
2. Ogni veicolo deve avere almeno un tipo di alimentazione associato.
3. Un utente non può essere contemporaneamente proprietario e collaboratore dello stesso veicolo.

**Condivisioni e autorizzazioni**

4. L'accettazione di un invito deve portare la condivisione dallo stato `IN_ATTESA` allo stato `ATTIVA`.
5. La revoca di una collaborazione deve impostare lo stato `REVOCATA`, valorizzare `data_fine` e bloccare immediatamente ulteriori operazioni del collaboratore sul veicolo.
6. Una collaborazione `REVOCATA` può essere ripristinata entro 30 giorni utilizzando la stessa riga. Il ripristino imposta `stato` ad `ATTIVA`, aggiorna `data_inizio` alla data del ripristino e riporta `data_fine` a NULL.
7. Gli inviti in stato `IN_ATTESA` possono essere annullati dal proprietario, eliminando la relativa riga.
8. Gli inviti ancora in attesa scadono automaticamente dopo 30 giorni dalla data di invio. La relativa riga deve essere eliminata e l'invito non deve più poter essere accettato.
9. Le collaborazioni in stato `REVOCATA` non ripristinate entro 30 giorni devono essere eliminate automaticamente.
10. Dopo l'eliminazione di una condivisione scaduta, un nuovo invito per la stessa coppia utente-veicolo deve creare una nuova riga in stato `IN_ATTESA`.
11. Le operazioni dei collaboratori devono rispettare i permessi definiti nella sezione 2.3.1. Il proprietario mantiene i permessi completi sul veicolo; il collaboratore può inserire rifornimenti e modificare esclusivamente i propri rifornimenti, senza poterli eliminare o modificare i dati del veicolo.
12. L'eliminazione di una condivisione non deve comportare l'eliminazione del veicolo né dei dati a esso associati.

**Rifornimenti**

13. Ogni rifornimento deve riferirsi a un veicolo, a un utente e a un tipo di alimentazione esistenti.
14. La quantità e l'unità di misura devono rispettare le regole previste per la tipologia di alimentazione.
15. Per le alimentazioni non elettriche, `tipo_ricarica` deve essere NULL. Per l'alimentazione `ELETTRICO` può essere NULL oppure assumere i valori `CASA` e `COLONNINA`.
16. Il backend deve verificare la coerenza tra il tipo di alimentazione del rifornimento e le caratteristiche del veicolo.
17. Il chilometraggio deve essere coerente con i dati registrati. La specifica completa delle regole per la gestione di eventuali correzioni del chilometraggio dovrà essere definita in una fase successiva.

**Categorie di spesa**

18. La gerarchia delle categorie deve rispettare la profondità massima di due livelli: categoria principale e sottocategoria.
19. I nomi delle categorie principali devono essere univoci.
20. Le sottocategorie devono avere un nome univoco all'interno della stessa categoria principale.

### 5.3 Processi automatici per le condivisioni

La gestione delle scadenze delle condivisioni richiede un processo periodico automatico eseguito dal backend.

Il processo dovrà individuare ed eliminare:

- Le righe CONDIVISIONE in stato `IN_ATTESA` con `data_invito` antecedente a 30 giorni.
- Le righe CONDIVISIONE in stato `REVOCATA` con `data_fine` antecedente a 30 giorni.

Il processo deve eliminare esclusivamente le righe della tabella CONDIVISIONE, senza propagare la cancellazione ai veicoli o ai dati associati.

La tecnologia da utilizzare per l'esecuzione periodica del processo sarà definita durante l'implementazione del backend.

### 5.4 Stato di implementazione dei vincoli

I vincoli CHECK, UNIQUE e le chiavi esterne descritti in questa sezione sono già stati definiti nei modelli ORM e sottoposti a verifiche strutturali.

Sono stati verificati:

- La presenza delle dieci entità ORM.
- La configurazione delle relazioni tra i modelli.
- Le chiavi primarie e i vincoli di unicità.
- I vincoli CHECK relativi agli stati, ai valori ammessi e ai campi numerici.
- La nullabilità delle colonne.
- I tipi e la precisione dei campi numerici.
- Le 16 chiavi esterne e le rispettive regole `ON DELETE`.

I controlli applicativi descritti nella sezione 5.2 e il processo periodico descritto nella sezione 5.3 dovranno essere realizzati e verificati durante lo sviluppo del backend.

La generazione e l'applicazione della prima migrazione Alembic saranno effettuate dopo il completamento e la verifica dell'allineamento tra modello dati, modelli ORM e documentazione.

## 6. Decisioni progettuali

Le seguenti decisioni sono state adottate durante la progettazione di CarbuLog e costituiscono i riferimenti per la realizzazione del database, del backend e dell'applicazione Android.

### 6.1 Utenti e condivisione dei veicoli

- Il proprietario di un veicolo viene identificato direttamente tramite l'attributo `proprietario_id` della tabella VEICOLO.
- La condivisione dei veicoli viene gestita tramite la tabella CONDIVISIONE.
- È previsto esclusivamente il ruolo `COLLABORATORE`.
- Il proprietario mantiene tutti i permessi sul proprio veicolo.
- Il collaboratore può visualizzare il veicolo, i rifornimenti e le statistiche, inserire rifornimenti e modificare esclusivamente quelli da lui registrati.
- Il collaboratore non può eliminare rifornimenti, modificare i dati del veicolo, eliminare il veicolo, invitare altri utenti o revocare collaborazioni.
- Il backend è responsabile dei controlli di autorizzazione.
- Gli stati ammessi per una condivisione sono `IN_ATTESA`, `ATTIVA` e `REVOCATA`.
- L'accettazione di un invito porta la condivisione da `IN_ATTESA` ad `ATTIVA`.
- La revoca di una collaborazione blocca immediatamente l'accesso del collaboratore alle operazioni sul veicolo e imposta lo stato `REVOCATA`.
- Una collaborazione revocata può essere ripristinata entro 30 giorni.
- Il ripristino riutilizza la stessa riga della tabella CONDIVISIONE, aggiorna `data_inizio` alla data del ripristino e azzera `data_fine`.
- La data di invio dell'invito viene registrata in `data_invito` e non viene modificata durante l'accettazione o il ripristino.
- Gli inviti in attesa possono essere annullati dal proprietario, eliminando la relativa riga.
- Gli inviti in stato `IN_ATTESA` scadono automaticamente dopo 30 giorni dall'invio e vengono eliminati.
- È previsto un vincolo di unicità sulla coppia `utente_id` e `veicolo_id`, valido per tutti gli stati della condivisione finché la relativa riga esiste.
- Dopo 30 giorni senza ripristino, la riga di una collaborazione revocata viene eliminata definitivamente.
- Un nuovo invito successivo all'eliminazione della precedente riga crea una nuova condivisione in stato `IN_ATTESA`.
- L'eliminazione della condivisione non elimina il veicolo né i dati registrati su di esso.

### 6.2 Veicoli e alimentazioni

- Le tipologie di alimentazione sono gestite attraverso una tabella dedicata, ALIMENTAZIONE.
- Il valore convenzionale `ELETTRICO` identifica l'alimentazione elettrica.
- Un veicolo può utilizzare più tipologie di alimentazione.
- Ogni veicolo deve essere associato ad almeno una tipologia di alimentazione.
- I dati obbligatori del veicolo sono nome personalizzato, marca, modello e almeno un tipo di alimentazione.
- Gli altri dati del veicolo sono facoltativi.

### 6.3 Rifornimenti e ricariche elettriche

- RIFORNIMENTO gestisce sia i rifornimenti tradizionali sia le ricariche elettriche.
- L'importo totale rappresenta sempre il valore effettivamente pagato.
- La quantità e il prezzo unitario possono essere facoltativi, secondo le regole previste per la tipologia di alimentazione.
- Per le ricariche elettriche è possibile registrare anche soltanto l'importo totale, senza indicare la quantità in kWh.
- Il campo `tipo_ricarica` è utilizzato esclusivamente per l'alimentazione `ELETTRICO` e può assumere i valori `CASA` e `COLONNINA`, oppure essere NULL.
- Per le altre tipologie di alimentazione, `tipo_ricarica` deve essere NULL.
- Il chilometraggio del veicolo è obbligatorio per ogni rifornimento; il chilometraggio dell'ultimo rifornimento è facoltativo.
- L'applicazione può calcolare la distanza percorsa tra due rifornimenti, ma il risultato può essere modificato manualmente.
- Non viene mantenuto uno storico dettagliato delle modifiche ai rifornimenti.
- Non viene utilizzata una tabella AUDIT_LOG.
- Non vengono memorizzate coordinate GPS o fotografie dei rifornimenti.

### 6.4 Spese, manutenzioni e promemoria

- Le spese sono associate a un veicolo, a un utente e a una categoria.
- Le categorie di spesa possono essere organizzate su un massimo di due livelli: categoria principale e sottocategoria.
- I nomi delle categorie devono essere univoci all'interno dello stesso livello gerarchico e dello stesso genitore.
- Le categorie principali devono avere nomi univoci; il relativo controllo viene effettuato dal backend.
- Le manutenzioni possono contenere informazioni facoltative, tra cui tipologia, descrizione, data, chilometraggio, costo e prossima scadenza.
- I promemoria possono avere una scadenza temporale, una scadenza basata sul chilometraggio oppure entrambe.
- Ogni promemoria deve avere almeno una delle due scadenze valorizzata.
- Gli stati ammessi per un promemoria sono `ATTIVO`, `COMPLETATO` e `ARCHIVIATO`.

### 6.5 Precisione e vincoli numerici

- Gli importi di RIFORNIMENTO e SPESA vengono memorizzati con due cifre decimali.
- I costi di MANUTENZIONE vengono memorizzati con due cifre decimali.
- Le quantità dei rifornimenti vengono memorizzate con tre cifre decimali.
- I prezzi unitari dei rifornimenti vengono memorizzati con quattro cifre decimali.
- Il campo `km_ultimo_rifornimento` viene memorizzato con tre cifre decimali.
- Gli importi, le quantità e i prezzi unitari non possono assumere valori negativi.
- I costi delle manutenzioni non possono essere negativi quando valorizzati.

### 6.6 Integrità referenziale e cancellazione dei dati

- L'eliminazione di un veicolo comporta l'eliminazione delle relative condivisioni, alimentazioni associate, spese, manutenzioni, promemoria e rifornimenti.
- L'eliminazione di un utente proprietario di veicoli viene impedita tramite `ON DELETE RESTRICT`.
- L'eliminazione di un utente che ha registrato dati viene impedita finché esistono registrazioni associate a tale utente.
- L'eliminazione di un utente comporta l'eliminazione delle sue righe di CONDIVISIONE.
- L'eliminazione di una categoria viene impedita se presenta sottocategorie o spese associate.
- L'eliminazione di un tipo di alimentazione viene impedita se è utilizzato da un veicolo o da un rifornimento.
- La cancellazione di un account utente sarà gestita attraverso una procedura specifica, da definire durante lo sviluppo applicativo.

Le regole di cancellazione sono implementate mediante le politiche `ON DELETE CASCADE` e `ON DELETE RESTRICT` definite sulle chiavi esterne.

## 7. Aspetti ancora da definire

La progettazione del modello dati e la realizzazione dei modelli ORM hanno permesso di definire gran parte delle regole strutturali e dei vincoli del database.

Restano tuttavia alcuni aspetti da approfondire e completare durante le successive fasi di sviluppo.

### 7.1 Gestione delle condivisioni

- Definizione della tecnologia da utilizzare per l'esecuzione periodica del processo automatico che elimina gli inviti `IN_ATTESA` scaduti e le collaborazioni `REVOCATA` da oltre 30 giorni.

### 7.2 Alimentazioni

- Definizione dell'elenco iniziale delle tipologie di alimentazione da inserire nella tabella ALIMENTAZIONE e delle rispettive unità di misura predefinite.

### 7.3 Rifornimenti e chilometraggio

- Definizione delle regole applicative per la gestione delle correzioni del chilometraggio, soprattutto quando viene modificato un rifornimento precedente.
- Definizione dei controlli di coerenza tra il chilometraggio dei diversi rifornimenti e quello registrato per il veicolo.

### 7.4 Manutenzioni e promemoria

- Approfondimento della gestione delle scadenze basate sul chilometraggio per gli interventi di manutenzione.
- Definizione delle modalità con cui l'applicazione segnala e gestisce i promemoria in prossimità delle rispettive scadenze.

### 7.5 Gestione degli account

- Definizione della procedura specifica per la cancellazione di un account utente, considerando i vincoli di integrità referenziale e i dati associati all'utente.

Gli aspetti sopra elencati non modificano le decisioni già adottate per il modello dati e i vincoli ORM, salvo eventuali successive revisioni progettuali.

## 8. Stato dell'implementazione e attività successive

Il modello dati descritto in questo documento è stato tradotto in classi ORM utilizzando SQLAlchemy 2.

### 8.1 Modelli ORM realizzati

Sono state implementate le seguenti dieci entità:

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

Per ciascun modello sono stati definiti gli attributi, i tipi di dato, la nullabilità, le chiavi primarie, le chiavi esterne e i vincoli previsti dal modello progettuale.

Sono state inoltre configurate le relazioni tra i modelli e le relative regole di integrità referenziale.

### 8.2 Configurazione e verifiche ORM

I modelli ORM sono stati sottoposti a verifiche strutturali che hanno riguardato:

- Caricamento di tutte le entità.
- Configurazione delle relazioni e dei mapper SQLAlchemy.
- Verifica delle chiavi primarie e dei vincoli UNIQUE.
- Verifica dei vincoli CHECK.
- Verifica della nullabilità delle colonne.
- Verifica dei tipi numerici e della relativa precisione.
- Verifica delle chiavi esterne e delle regole `ON DELETE`.
- Verifica dei valori predefiniti e dei comportamenti di aggiornamento automatico.

Le verifiche strutturali sono state completate con esito positivo.

### 8.3 Configurazione di Alembic

Alembic è stato inizializzato e configurato per utilizzare i metadati dei modelli SQLAlchemy.

La configurazione prevede:

- Recupero dell'URL di connessione al database dalla configurazione del backend.
- Utilizzo di `Base.metadata` come riferimento per il rilevamento delle strutture ORM.
- Abilitazione del confronto dei tipi di dato tramite `compare_type=True`.
- Esecuzione dei comandi Alembic all'interno del container Docker del backend.

La connessione tra Alembic e il database MariaDB è stata verificata. Non è ancora stata generata né applicata una migrazione iniziale.

### 8.4 Attività successive

Le successive attività previste sono:

1. Completamento della verifica di coerenza tra documentazione, modello ER e modelli ORM.
2. Eventuali correzioni dei modelli ORM conseguenti alla verifica.
3. Generazione della prima migrazione Alembic.
4. Revisione del file di migrazione generato e verifica delle tabelle, delle chiavi esterne e dei vincoli.
5. Applicazione della migrazione al database MariaDB.
6. Verifica della struttura effettivamente creata nel database.
7. Implementazione dei controlli applicativi, delle autorizzazioni e delle transizioni degli stati delle condivisioni.
8. Implementazione del processo periodico di eliminazione delle condivisioni scadute.
9. Realizzazione dei test automatici per verificare il comportamento del database e del backend.

La prima migrazione dovrà essere generata soltanto dopo aver completato e verificato l'allineamento tra documentazione, modello dati e modelli ORM.