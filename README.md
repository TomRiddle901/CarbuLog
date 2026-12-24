<div style="align-content: center">

# CarbuLog

### Tutti i costi dei tuoi veicoli, sotto controllo.

Applicazione Android open source per registrare rifornimenti, ricariche elettriche, spese e manutenzioni, con un backend personale e gestione centralizzata dei dati.

[![Android](https://img.shields.io/badge/Android-App-3DDC84?style=flat-square&logo=android&logoColor=white)](https://developer.android.com/)
[![Kotlin](https://img.shields.io/badge/Kotlin-2.2.10-7F52FF?style=flat-square&logo=kotlin&logoColor=white)](https://kotlinlang.org/)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![MariaDB](https://img.shields.io/badge/MariaDB-11.4-003545?style=flat-square&logo=mariadb&logoColor=white)](https://mariadb.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/TomRiddle901/CarbuLog?style=flat-square&logo=github)](https://github.com/TomRiddle901/CarbuLog)

[Funzionalità](#-funzionalità) · [Architettura](#-architettura) · [Tecnologie](#-tecnologie) · [Installazione](#-installazione) · [Documentazione](#-documentazione) · [Licenza](#-licenza)

</div>

---

## Il progetto

CarbuLog nasce con l'obiettivo di offrire uno strumento unico per monitorare i costi legati all'utilizzo dei propri veicoli.

L'applicazione permette di organizzare le informazioni relative a carburante, ricariche elettriche, spese e manutenzioni, offrendo una visione complessiva dei costi sostenuti nel tempo.

Il progetto adotta un'architettura client-server: l'applicazione Android comunica con un backend personale, che gestisce la logica applicativa e la memorizzazione dei dati attraverso un database MariaDB.

**Principi del progetto:** controllo dei propri dati, modularità, trasparenza, flessibilità e possibilità di ospitare autonomamente il backend.

## Funzionalità

CarbuLog è progettato per offrire le seguenti funzionalità:

- **Veicoli:** gestione di più veicoli, con supporto per diverse tipologie di alimentazione.
- **Rifornimenti:** registrazione dei rifornimenti di carburante e delle ricariche elettriche.
- **Spese:** registrazione delle spese associate ai veicoli, con categorie personalizzabili.
- **Manutenzioni:** storico degli interventi effettuati e gestione delle relative scadenze.
- **Promemoria:** gestione di scadenze come tagliando, bollo auto e assicurazione.
- **Statistiche:** analisi dei costi per chilometro, andamento settimanale e mensile.
- **Previsioni:** strumenti per stimare l'andamento futuro delle spese.
- **Condivisione:** possibilità di condividere i veicoli con altri utenti attraverso due ruoli:
  - **Collaboratore:** può visualizzare i dati del veicolo, creare rifornimenti, spese, manutenzioni e promemoria, e modificare o eliminare esclusivamente i record creati da lui.
  - **Lettore:** può soltanto visualizzare i dati del veicolo e i relativi record.
  - **Proprietario:** mantiene il controllo completo del veicolo, dei suoi dati, di tutti i record e della gestione delle condivisioni.
- **Sincronizzazione:** gestione centralizzata dei dati attraverso il backend.

Le funzionalità sono in fase di sviluppo e integrazione progressiva. La disponibilità effettiva dipende dallo stato di avanzamento dei singoli componenti.

## Architettura

CarbuLog utilizza un'architettura client-server composta da tre elementi principali:

| Componente | Responsabilità |
|:--|:--|
| Applicazione Android | Interfaccia utente e interazione con il backend |
| Backend FastAPI | API REST, autenticazione, autorizzazione e logica applicativa |
| Database MariaDB | Memorizzazione persistente dei dati |

Il backend è progettato per essere eseguito su un server personale tramite Docker e Docker Compose.

L'applicazione Android non comunica direttamente con MariaDB: tutte le operazioni vengono gestite attraverso le API REST.

## Tecnologie

| Livello | Tecnologia |
|:--|:--|
| Applicazione Android | Kotlin |
| UI Android | Jetpack Compose |
| Ambiente Android | Android Studio |
| Backend | Python 3.13 |
| Framework API | FastAPI |
| Server ASGI | Uvicorn |
| ORM | SQLAlchemy 2 |
| Database | MariaDB 11.4 |
| Driver database | PyMySQL |
| Migrazioni | Alembic |
| Validazione | Pydantic |
| Autenticazione | JWT e Argon2 |
| Containerizzazione | Docker e Docker Compose |
| Test backend | Pytest e HTTPX |

## Struttura del repository

```text
CarbuLog/
├── app/                        # Applicazione Android
│   └── src/
│       └── main/
│           └── java/           # Codice Kotlin
│
├── backend/                    # Backend FastAPI
│   ├── app/
│   │   ├── api/                # Endpoint REST
│   │   ├── core/               # Configurazione e sicurezza
│   │   ├── database/           # Connessione al database
│   │   ├── models/             # Modelli ORM
│   │   ├── repositories/       # Accesso ai dati
│   │   ├── schemas/            # Schemi Pydantic
│   │   └── services/           # Logica applicativa
│   │
│   ├── migrations/             # Migrazioni Alembic
│   ├── tests/                  # Test automatici
│   ├── integration_tests/      # Test di integrazione
│   ├── docs/                   # Documentazione tecnica
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── docker-compose.override.yml
│   └── README.md
│
├── docs/                       # Documentazione generale
├── LICENSE
└── README.md
```

## Installazione

CarbuLog è attualmente in fase di sviluppo. Le istruzioni per predisporre l'ambiente e avviare i singoli componenti sono disponibili nelle rispettive guide.

### Backend

Per configurare e avviare il backend in ambiente locale sono necessari:

- Docker Engine.
- Docker Compose v2.
- Git.

La guida completa è disponibile in:

**[Backend – README e installazione](backend/README.md)**

### Applicazione Android

L'applicazione Android viene sviluppata con Kotlin e Jetpack Compose attraverso Android Studio.

Per contribuire allo sviluppo è necessario predisporre un ambiente Android Studio compatibile con le versioni degli strumenti definite nel progetto.

## Documentazione

La documentazione tecnica viene mantenuta insieme al codice sorgente, in modo da descrivere l'architettura e le decisioni progettuali.

### Backend

- [Architettura del backend](backend/docs/architecture/backend.md)
- [Configurazione Docker](backend/docs/architecture/docker.md)
- [Modello dei dati](backend/docs/database/data-model.md)
- [Gestione SQLAlchemy](backend/docs/database/sqlalchemy.md)
- [Endpoint API](backend/docs/api/endpoints.md)

### Applicazione Android

La documentazione specifica dell'applicazione Android verrà organizzata progressivamente durante lo sviluppo.

## Sicurezza

La sicurezza è una componente centrale dell'architettura di CarbuLog.

Il backend implementa:

- Autenticazione tramite JWT.
- Password protette tramite Argon2.
- Gestione delle sessioni con refresh token.
- Controllo degli accessi alle risorse.
- Controllo degli accessi ai veicoli basato sui ruoli di proprietario, collaboratore e lettore.
- Autorizzazioni differenziate per visualizzazione, creazione, modifica ed eliminazione dei record.
- Protezione dei dati anagrafici e della gestione delle condivisioni, riservate al proprietario.
- Gestione delle credenziali tramite variabili d'ambiente.

Le informazioni sensibili non devono essere pubblicate nel repository.

Il file `.env` è escluso dal controllo di versione. Il file `.env.example` fornisce un modello per la configurazione dell'ambiente.

## Test

Il backend dispone di una suite di test automatizzati basata su Pytest.

Sono inoltre presenti test di integrazione dedicati a MariaDB, utilizzati per verificare scenari specifici, tra cui la gestione della concorrenza.

La copertura dei test viene ampliata progressivamente durante lo sviluppo.

## Stato del progetto

<badge color="warning">In sviluppo</badge>

CarbuLog è un progetto open source in fase di sviluppo attivo.

Il backend dispone già delle principali componenti architetturali, del sistema di autenticazione, dei modelli applicativi, delle API e dei test automatici.

L'applicazione Android e l'integrazione tra i diversi componenti vengono sviluppate progressivamente.

## Contribuire

Il progetto è open source e il contributo di altri sviluppatori è benvenuto.

Prima di proporre modifiche, è consigliato consultare la documentazione tecnica e verificare lo stato delle funzionalità implementate.

Le modifiche dovrebbero mantenere la struttura architetturale esistente, includere i test necessari e aggiornare la documentazione quando opportuno.

## Licenza

CarbuLog è distribuito sotto licenza **[MIT](LICENSE)**.

Copyright (c) 2026 [TomRiddle901](https://github.com/TomRiddle901).

Consulta il file `LICENSE` per il testo completo della licenza.

---

<div align="center">

**CarbuLog** · Open source · Self-hosted · Android

[GitHub Repository](https://github.com/TomRiddle901/CarbuLog)

</div>