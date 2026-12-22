# CarbuLog

**CarbuLog** è un progetto open source per Android pensato per registrare, organizzare e analizzare i costi legati all'utilizzo dei propri veicoli.

L'obiettivo è offrire un unico strumento per tenere traccia di rifornimenti, ricariche elettriche, spese, manutenzioni e scadenze, con i dati gestiti centralmente attraverso un backend personale.

Il progetto è attualmente in fase di sviluppo.

## Funzionalità

CarbuLog è progettato per supportare:

- **Gestione dei veicoli:** registrazione e gestione di più veicoli.
- **Carburanti e ricariche elettriche:** registrazione dei rifornimenti e delle ricariche, con supporto per diverse tipologie di alimentazione.
- **Gestione delle spese:** registrazione delle spese associate ai veicoli, con categorie personalizzabili.
- **Manutenzione:** registrazione degli interventi effettuati e delle relative scadenze.
- **Promemoria:** gestione delle scadenze, ad esempio assicurazione, bollo auto e tagliando.
- **Statistiche:** analisi dei costi e dei consumi, sia per singolo veicolo sia considerando tutti i veicoli.
- **Condivisione:** possibilità di condividere un veicolo con altri utenti, assegnando specifici permessi.

Le funzionalità vengono implementate progressivamente. Non tutte sono ancora disponibili nell'applicazione Android.

## Architettura

Il progetto adotta un'architettura client-server.

- **Client Android:** interfaccia utilizzata dagli utenti per interagire con CarbuLog.
- **Backend:** API REST realizzata con FastAPI, responsabile della logica applicativa e della gestione dei dati.
- **Database:** MariaDB, utilizzato per la memorizzazione persistente delle informazioni.

L'applicazione Android comunica con il backend tramite HTTP. Il client non accede direttamente al database.

Il backend è progettato per poter essere eseguito su un server personale, mantenendo il controllo dei propri dati.

## Tecnologie utilizzate

| Componente | Tecnologie |
|---|---|
| Applicazione Android | Kotlin, Android Studio, Jetpack Compose |
| Backend | Python 3.13, FastAPI, Uvicorn |
| ORM | SQLAlchemy 2 |
| Database | MariaDB 11.4 |
| Migrazioni | Alembic |
| Autenticazione | JWT, Argon2 |
| Validazione dati | Pydantic |
| Containerizzazione | Docker, Docker Compose |
| Test backend | Pytest, HTTPX |

## Struttura del repository

```text
CarbuLog/
├── app/                    # Applicazione Android
│
├── backend/                # Backend FastAPI
│   ├── app/                # Codice applicativo
│   ├── migrations/         # Migrazioni Alembic
│   ├── tests/              # Test automatici
│   ├── integration_tests/  # Test di integrazione
│   ├── docs/               # Documentazione backend
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── docker-compose.override.yml
│   └── README.md
│
└── README.md
```

## Documentazione

La documentazione tecnica del backend è disponibile nella cartella `backend/docs/`.

In particolare:

- `backend/docs/architecture/backend.md`: architettura generale del backend.
- `backend/docs/architecture/docker.md`: configurazione Docker e modalità di esecuzione.
- `backend/docs/database/data-model.md`: modello dei dati e struttura del database.
- `backend/docs/database/sqlalchemy.md`: gestione del database tramite SQLAlchemy.
- `backend/docs/api/endpoints.md`: documentazione degli endpoint API.

## Avvio del backend

Per avviare il backend in ambiente di sviluppo sono necessari Docker Engine e Docker Compose.

Le istruzioni complete di installazione, configurazione e avvio sono disponibili in:

[`backend/README.md`](backend/README.md)

## Sicurezza

Le credenziali e le informazioni sensibili vengono gestite tramite variabili d'ambiente.

Il file `.env` non deve essere pubblicato nel repository. È disponibile un `.env.example` con i parametri necessari per predisporre l'ambiente.

Non utilizzare le credenziali di esempio in un ambiente di produzione.

## Stato del progetto

CarbuLog è un progetto in sviluppo attivo.

Le componenti Android e backend vengono sviluppate progressivamente, mantenendo aggiornati il codice, la struttura del database e la documentazione tecnica.

## Licenza

CarbuLog è distribuito sotto licenza [MIT](LICENSE).

Copyright (c) 2026 [TomRiddle901](https://github.com/TomRiddle901).

Consulta il file `LICENSE` per il testo completo della licenza.