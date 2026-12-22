# Security Policy

## 1. Introduzione

La sicurezza è un aspetto importante nello sviluppo di **CarbuLog**.

Il progetto adotta misure di sicurezza per proteggere gli account degli utenti, i dati dei veicoli e le informazioni memorizzate nel database.

Questa pagina descrive le versioni supportate e le modalità per segnalare eventuali vulnerabilità.

## 2. Versioni supportate

CarbuLog è attualmente in fase di sviluppo. Non sono ancora disponibili versioni stabili per le quali sia garantito un supporto continuativo.

| Versione | Supporto |
|---|---|
| Versioni in sviluppo | In fase di sviluppo |
| Versioni precedenti | Non garantito |

Le vulnerabilità individuate verranno valutate e, quando necessario, corrette nelle versioni successive.

## 3. Segnalazione di vulnerabilità

Se individui una possibile vulnerabilità di sicurezza, ti invitiamo a segnalarla responsabilmente.

**Non pubblicare vulnerabilità non corrette nelle issue pubbliche o nelle discussioni del repository.**

Per effettuare una segnalazione:

1. Accedi al repository GitHub di CarbuLog.
2. Utilizza la funzione **Report a vulnerability**, disponibile nella sezione Security, se abilitata.
3. Descrivi il problema nel modo più dettagliato possibile.

La segnalazione dovrebbe includere:

- Descrizione della vulnerabilità.
- Componenti interessati (Android, backend, API o database).
- Passaggi necessari per riprodurre il problema.
- Impatto potenziale sulla sicurezza.
- Eventuali prove o informazioni tecniche utili.

Se la segnalazione privata tramite GitHub non è disponibile, contatta direttamente il manutentore attraverso un canale privato.

## 4. Gestione delle segnalazioni

Le segnalazioni ricevute verranno analizzate per:

1. Verificare che il problema sia effettivamente riproducibile.
2. Valutare la gravità e il possibile impatto.
3. Individuare la causa del problema.
4. Sviluppare e verificare una correzione.
5. Documentare la risoluzione e pubblicare gli aggiornamenti necessari.

I tempi di risposta e di risoluzione possono variare in base alla complessità della vulnerabilità e allo stato di sviluppo del progetto.

## 5. Misure di sicurezza adottate

Il progetto prevede diverse misure di sicurezza, tra cui:

### Backend e autenticazione

- Hashing delle password tramite **Argon2**.
- Autenticazione basata su token JWT.
- Refresh token opachi, memorizzati nel database sotto forma di hash.
- Scadenza configurata per access token e refresh token.
- Controlli di autenticazione e autorizzazione sulle risorse.
- Gestione dei permessi in base alla proprietà del veicolo e al ruolo dell'utente.

### Database

- Utilizzo di query parametrizzate tramite SQLAlchemy.
- Separazione delle credenziali dal codice sorgente.
- Configurazione delle credenziali tramite variabili d'ambiente.
- Database non esposto direttamente sulla porta host nella configurazione Docker Compose di sviluppo.

### Configurazione e distribuzione

- Utilizzo di file `.env` esclusi dal repository.
- Presenza di `.env.example` per documentare le variabili necessarie.
- Isolamento dei servizi tramite Docker Compose.
- Utilizzo di secret dedicati per la firma dei token JWT.

Queste misure descrivono le scelte implementate nel progetto e non costituiscono una certificazione di sicurezza.

## 6. Responsabilità degli utenti

Chi utilizza o distribuisce un'istanza di CarbuLog è responsabile della corretta configurazione del proprio ambiente.

In particolare, si raccomanda di:

- Utilizzare password robuste e non riutilizzate.
- Generare un valore casuale e sufficientemente robusto per `JWT_SECRET`.
- Non condividere file `.env` o credenziali.
- Mantenere aggiornati sistema operativo, Docker e dipendenze.
- Proteggere l'accesso al server e al database.
- Utilizzare connessioni HTTPS negli ambienti accessibili tramite rete.
- Effettuare backup periodici e proteggerli adeguatamente.

## 7. Ambito della policy

Questa policy riguarda i componenti ufficiali del progetto CarbuLog, inclusi:

- Applicazione Android.
- Backend e API REST.
- Database e sistema di autenticazione.
- Configurazioni Docker e documentazione tecnica.

Non sono automaticamente inclusi i sistemi, i server o i servizi esterni gestiti autonomamente dagli utilizzatori del progetto.

## 8. Aggiornamenti

Questa policy potrà essere aggiornata nel corso dello sviluppo di CarbuLog, in modo da riflettere le nuove funzionalità, le modifiche architetturali e le misure di sicurezza introdotte.

---

**Progetto:** [CarbuLog](https://github.com/TomRiddle901/CarbuLog)  
**Maintainer:** [TomRiddle901](https://github.com/TomRiddle901)  
**Licenza:** MIT