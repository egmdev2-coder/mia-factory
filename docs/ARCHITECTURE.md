# Decisioni e limiti del pilota

## ADR 01 · Un controller, più esecutori

MIA è l'unico proprietario della coda. Non utilizza un database di rete e non richiede container. SQLite registra una prenotazione prima dell'avvio e blocca la duplicazione locale con BEGIN IMMEDIATE e chiave repository/issue. Un timeout del comando esterno non è una prova di mancato avvio. In quel caso si conserva la prenotazione per verifica umana.

```mermaid
flowchart TD
    G["GitHub Issues"] --> M["MIA · filtri e dipendenze"]
    M --> Q["SQLite · prenotazione"]
    Q --> L["AO locale"]
    Q --> R["AO su JEEG"]
    L --> P["Pull request"]
    R --> P
    P --> C["GitHub Actions"]
    C --> V{"Controlli"}
    V -->|Correggere| W["Sessione AO responsabile"]
    W --> P
    V -->|Conformi| H["Regole di merge GitHub"]
    H --> S["MIA · verifica chiusura"]
```

Gli host condividono il codice tramite Git e le PR, senza sincronizzare directory di lavoro in scrittura. Il routing usa il ruolo, senza fallback automatico. Se un nodo è offline il lavoro resta in attesa. Il limite configurato è un limite di incarichi registrati, non una misura in tempo reale di RAM, disponibilità quota o CPU. Riesamina i limiti dopo dieci PR. Misura tempo alla prima PR verde, interventi del proprietario, ritardi, regressioni e pressione della memoria.

## ADR 02 · AO gestisce le sessioni

I ruoli sono istruzioni ed esecutori selezionati per task. L'invio usa la CLI pubblica [ao spawn](https://docs.orchestrator.inc/cli/commands/) e un progetto registrato per clone. L'identificatore AO è derivato dal nome GitHub completo. Verifica gli origin dopo rinominazioni e migrazioni. Nessuna comunicazione fra terminali tramite copia di chat. Le prove durevoli rimangono nelle issue, nei documenti versionati, nei check e nelle PR. Una nota di requeue supporta il passaggio locale. Non viene importata automaticamente la cronologia dei provider.

## ADR 03 · Autorizzazioni e controllo

Le istruzioni in linguaggio naturale non costituiscono una sandbox. Il controller non esegue deploy. Gli agenti hanno accesso alle risorse dell'utente che li esegue. Proteggere i worker con account separati, token di minima autorità, branch rules, assenza di credenziali cloud di produzione e API MCP circoscritte. I worker non devono poter modificare il servizio di controllo, i suoi token o i controlli di qualità. Per codice non affidabile usare ambienti isolati separati dall'host MIA. Non abilitare l'invio automatico per repository pubblici o progetti con triage non fidato senza isolamento e approvazioni affidabili.

La dashboard è pensata per utente locale su macchina dedicata. Si lega a IPv4 loopback, controlla Host, Origin e un token per pausa/ripresa. Non protegge da processi locali malevoli. Non pubblicarla attraverso tunnel HTTP o reverse proxy senza controllo accessi. Gli agenti non ricevono segreti nel prompt. Le etichette descrivono incarichi e non concedono privilegi. Le protezioni effettive devono risiedere su GitHub e sugli account dei servizi.

## ADR 04 · Confini della versione

Il controller non implementa un motore di sprint o di gestione costi. Priorità, dipendenze e criteri devono essere curati su GitHub. I tentativi di correzione raccomandati nel prompt non sono un blocco rigido di AO. Il controllo mobile delle singole sessioni dipende da AO. L'invio di un report personalizzato o delle notifiche del controller non è incluso. I backup non sono cifrati dal programma. Il bootstrap scarica distribuzioni ufficiali ma non crea un'immagine bit-per-bit dell'host.

Per aggiornare il controller, salva la coda, verifica la revisione e le differenze del catalogo, esegui la suite, reinstalla tramite setup e prova un worker alla volta. Un aggiornamento del catalogo non sovrascrive i target, i modelli o gli MCP già configurati.
