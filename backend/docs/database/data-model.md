# Modello dei dati – CarbuLog

**Percorso:** `backend/docs/database/data-model.md`  
**Stato:** Progettazione e implementazione ORM in corso  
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
| ruolo | VARCHAR | NOT NULL, DEFAULT 'COLLABORATORE' | Ruolo assegnato |
| stato | VARCHAR | NOT NULL | Stato della condivisione |
| data_invito | DATETIME | NOT NULL | Data e ora di invio dell'invito |
| data_inizio | DATETIME | NULL | Data e ora di attivazione della collaborazione |
| data_fine | DATETIME | NULL | Data e ora di revoca della collaborazione |

Il sistema prevede esclusivamente il ruolo:

- `COLLABORATORE`

Il valore del ruolo è inoltre controllato da un vincolo CHECK che ammette esclusivamente `COLLABORATORE`.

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

La relazione ricorsiva tramite `

## 5. Vincoli di integrità e controlli applicativi

Oltre ai vincoli dichiarati sulle singole colonne, il backend dovrà verificare le seguenti condizioni:

1. Un veicolo deve essere associato a un proprietario esistente.
2. Un veicolo deve avere almeno un'alimentazione.
3. Un utente non può essere proprietario e collaboratore dello stesso veicolo.
4. Deve esistere al massimo una riga CONDIVISIONE per ogni coppia `utente_id` e `veicolo_id`, indipendentemente dallo stato.
5. Il campo `stato` di CONDIVISIONE deve ammettere esclusivamente `IN_ATTESA`, `ATTIVA` e `REVOCATA`.
6. L'accettazione di un invito porta la condivisione da `IN_ATTESA` ad `ATTIVA`.
7. La revoca porta la condivisione ad `REVOCATA` e blocca immediatamente ulteriori operazioni sul veicolo.
8. Una collaborazione `REVOCATA` può essere ripristinata entro 30 giorni utilizzando la stessa riga; il ripristino imposta `stato` ad `ATTIVA`, `data_inizio` alla data del ripristino e `data_fine` a `NULL`.
9. Le condivisioni `REVOCATA` non ripristinate entro 30 giorni devono essere eliminate automaticamente.
10. L'eliminazione di una condivisione non deve comportare l'eliminazione dei dati del veicolo.
11. Un nuovo invito successivo alla scadenza dei 30 giorni deve creare una nuova riga di CONDIVISIONE, inizialmente `IN_ATTESA`.
12. Le operazioni di un collaboratore devono rispettare i permessi assegnati.
13. Un rifornimento deve riferirsi a un veicolo, a un utente e a un'alimentazione esistenti.
14. La quantità deve rispettare le regole previste per la tipologia di alimentazione.
15. Il campo `tipo_ricarica` deve essere utilizzato esclusivamente per le ricariche elettriche.
16. Gli importi e le quantità non devono assumere valori negativi.
17. Il chilometraggio deve essere coerente con i dati registrati.
18. Una spesa deve essere associata a una categoria esistente.
19. Le relazioni tra le tabelle devono rispettare i vincoli di integrità referenziale.

I controlli relativi alle autorizzazioni e alle condizioni dipendenti da più attributi vengono implementati nel backend. Non è sufficiente affidarsi ai soli vincoli delle colonne del database.

I controlli sui valori numerici, compreso il divieto di importi e quantità negativi, dovranno essere verificati e implementati attraverso opportuni vincoli del database e validazioni applicative. La loro presenza effettiva nei modelli ORM deve essere verificata prima della generazione della migrazione.

L'eliminazione automatica delle condivisioni scadute dovrà essere eseguita da un processo periodico del backend, che individua le righe revocate da oltre 30 giorni e le elimina.

L'eliminazione deve interessare esclusivamente la riga della tabella CONDIVISIONE. Non deve propagarsi alle registrazioni associate al veicolo.

## 6. Decisioni progettuali

Le seguenti decisioni sono state adottate durante la progettazione:

- Il proprietario di un veicolo viene identificato direttamente tramite `proprietario_id`.
- La condivisione dei veicoli viene gestita tramite la tabella CONDIVISIONE.
- È previsto esclusivamente il ruolo COLLABORATORE.
- Il proprietario mantiene tutti i permessi sul proprio veicolo.
- Il backend è responsabile dei controlli di autorizzazione.
- Gli stati ammessi per una condivisione sono `IN_ATTESA`, `ATTIVA` e `REVOCATA`.
- L'accettazione di un invito porta la condivisione da `IN_ATTESA` ad `ATTIVA`.
- La revoca di una collaborazione blocca immediatamente l'accesso al veicolo e imposta lo stato `REVOCATA`.
- Una collaborazione revocata può essere ripristinata entro 30 giorni.
- Il ripristino riutilizza la stessa riga della tabella CONDIVISIONE, aggiorna `data_inizio` e azzera `data_fine`.
- È previsto un vincolo di unicità sulla coppia `utente_id` e `veicolo_id`, valido per tutti gli stati della condivisione.
- Dopo 30 giorni senza ripristino, la riga della condivisione viene eliminata definitivamente.
- Un nuovo invito successivo alla scadenza crea una nuova riga.
- L'eliminazione della condivisione non elimina i dati registrati sul veicolo.
- Le tipologie di alimentazione sono gestite attraverso una tabella dedicata.
- Il valore convenzionale `ELETTRICO` identifica l'alimentazione elettrica.
- Un veicolo può utilizzare più tipologie di alimentazione.
- RIFORNIMENTO gestisce sia i rifornimenti tradizionali sia le ricariche elettriche.
- L'importo totale rappresenta sempre il valore effettivamente pagato.
- Non viene mantenuto uno storico dettagliato delle modifiche ai rifornimenti.
- Non viene utilizzata una tabella AUDIT_LOG.
- Non vengono memorizzate coordinate GPS o fotografie dei rifornimenti.
- Gli importi di SPESA e MANUTENZIONE vengono memorizzati con due cifre decimali.

## 7. Aspetti ancora da definire

Alcuni dettagli dovranno essere stabiliti prima della realizzazione definitiva dei modelli ORM e delle migrazioni:

- Significato di `data_inizio` per una condivisione ancora `IN_ATTESA`.
- Regole di annullamento e di eventuale scadenza degli inviti ancora `IN_ATTESA`.
- Modalità tecnica di esecuzione del processo automatico di eliminazione delle condivisioni `REVOCATA` da oltre 30 giorni.
- Valori ammessi per le tipologie di alimentazione e relative unità di misura.
- Regole di gestione delle categorie di spesa.
- Valori ammessi per lo stato dei promemoria.
- Gestione delle scadenze basate su data e chilometraggio.
- Regole di aggiornamento del chilometraggio del veicolo.
- Vincoli definitivi per impedire importi e quantità negativi.
- Regole di cancellazione delle entità collegate tramite chiavi esterne (`ON DELETE`).

Questi aspetti non devono essere considerati già definiti soltanto perché alcune colonne sono presenti nel diagramma ER.

## 8. Implementazione futura

Il modello descritto costituisce la base per la realizzazione delle classi ORM tramite SQLAlchemy 2.

La procedura prevista sarà:

1. Creazione delle classi ORM corrispondenti alle entità.
2. Definizione delle chiavi primarie e delle chiavi esterne.
3. Definizione delle relazioni tra i modelli.
4. Definizione dei vincoli di integrità.
5. Implementazione delle regole di autorizzazione, dei tre stati della condivisione e delle relative transizioni.
6. Configurazione del processo periodico di eliminazione delle condivisioni scadute.
7. Configurazione di Alembic per il rilevamento dei modelli.
8. Generazione e verifica della prima migrazione.
9. Applicazione della migrazione al database MariaDB.
10. Verifica delle tabelle e dei vincoli creati.

Le migrazioni dovranno essere generate soltanto dopo aver completato e verificato il modello dei dati.