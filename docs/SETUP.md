# Installazione dei nodi

## 1 · Prerequisiti e installazione

Usa un account macOS standard dedicato e un volume cifrato. Il percorso assistito è per macOS Apple Silicon in modalità nativa. Installa gli strumenti Apple con `xcode-select --install` e [Homebrew](https://brew.sh/). Segui le istruzioni finali di Homebrew per il PATH. Non lanciare gli script come root.

Installa uv con `brew install uv` se necessario. Segui [l’avvio rapido via uvx](../README.md#1-avvia-il-setup) da una cartella qualsiasi. Esegui `uvx --from git+https://github.com/egmdev2-coder/mia-factory.git mia setup` per aprire il [menu interattivo](CONSOLE.md). Controlla nodo e profilo, poi digita `INSTALLA` oppure premi Invio per annullare. Con il nodo esplicito il setup mostra il piano finché non aggiungi `--apply`. Fissa lo stesso SHA sui due nodi. I comandi seguenti sono l’alternativa per chi possiede già il clone.

| Nodo | Comando |
| --- | --- |
| Server | `bash scripts/setup.sh mia --apply` |
| Worker | `bash scripts/setup.sh jeeg --apply` |

Il setup controlla Git, installa le CLI mancanti (gh, Claude Code, Codex, agy e AO) e reinstalla la CLI MIA con Python 3.12 tramite uv. La CLI resta disponibile anche dopo la pulizia della cache uvx. La prima installazione di AO CLI richiede la [release 0.16.3](https://github.com/OrchestratorInc/agent-orchestrator/releases/tag/v0.16.3). Un AO già presente viene mantenuto. Controlla la compatibilità prima di un aggiornamento. Homebrew e lo script ufficiale agy usano le versioni disponibili al momento. Il setup riproduce ruoli e configurazioni, senza garantire binari identici nel tempo.

Gli installer remoti di [AO](https://docs.orchestrator.inc/installation/) e [Antigravity](https://antigravity.google/docs/getting-started/?tab=cli) vengono scaricati via HTTPS e lanciati solo dopo `INSTALLA` o con `--apply`. Se preferisci ispezionarli, installa le CLI manualmente prima dello script. Conserva uno storico privato delle versioni. Non installare il vecchio pacchetto npm di AO.

```bash
export PATH="$HOME/.local/bin:$(uv tool dir --bin):$PATH"
mia doctor --full
ao doctor
ao spawn --help
ao remote --help
```

Se manca un comando, riapri la shell e verifica il PATH. Conferma la presenza di `--host`, `--issue`, `--permission` e `--project`. Il percorso risolto da `mia doctor` da solo non conferma il login.

### Aggiornare una CLI 0.2.0 già installata

La distribuzione Python ora si chiama `mia-jeeg`. Il percorso di configurazione, il nome del repository e i comandi `mia` e `mia-factory` restano invariati. Se il Mac non ha già la CLI, salta questo paragrafo.

1. Esegui `uv tool list`. Procedi solo se il vecchio pacchetto `mia-factory` corrisponde alla tua installazione MIA. Se trovi un altro programma con lo stesso nome, fermati e controlla i percorsi.
2. Ferma il servizio con `mia service stop` se attivo, chiudi eventuali sessioni `mia serve` e salva una copia privata di `MIA_HOME` (di default `~/.config/mia-factory`).
3. Rimuovi la vecchia CLI con `uv tool uninstall mia-factory`. Il setup evita di sovrascrivere eseguibili in conflitto.
4. Ripeti il setup su ciascun nodo mantenendo ambiente, nodo e profilo. Controlla `mia --version`, `mia doctor` e su MIA `mia status`. Se usavi il servizio, riparti con `mia service monitor`.

## 2 · Identità e servizio AO

Accedi con ciascun client sul Mac che deve usarlo. Avvia `claude`, `codex` e `agy` in una cartella vuota e completa gli accessi interattivi. Scegli i piani personali se disponibili, senza impostare fallback API. Non copiare le sessioni OAuth da un computer all'altro. Controlla quote e costi effettivi nel provider.

Per monitorare un’intera organizzazione usa la [GitHub App in sola lettura](ORGANIZATIONS.md). Puoi saltare il login gh sul controller dedicato alla sola osservazione.

Per i target espliciti su GitHub privilegia un'identità limitata ai soli repository del pilota. Inizia con lettura di contenuti, issue, pull request e Actions. Non lasciare credenziali di amministrazione o produzione nell'ambiente dei worker. Se usi GitHub CLI in un account dedicato, controlla il perimetro di accesso anche lato GitHub.

```bash
gh auth login --hostname github.com --web
gh auth status
mia service ao-install
ao service status
ao doctor
```

Usa un solo daemon per host. Se hai scelto AO Desktop e questo gestisce già il daemon, ometti `mia service ao-install`. Per MIA attiva in macOS l'opzione per impedire lo stop automatico quando alimentato e lo schermo è spento. Mantieni il Mac aperto, ventilato e collegato. Dopo un riavvio controlla login utente, FileVault e servizi. Un LaunchAgent richiede la sessione utente.

## 3 · Trasporto MIA → JEEG e telefono

Per la modalità distribuita documentata da [AO CLI](https://docs.orchestrator.inc/cli/) accedi allo stesso account AO sui due Mac. L'accesso remoto gestito da AO usa un tunnel Cloudflare che termina TLS. Abilitalo solo se è compatibile con la riservatezza del codice. Lo script non lo apre. La sola modalità LAN non equivale alla risoluzione dei nomi tramite account usata da `--host`.

Su **JEEG** esegui

```bash
ao login
ao remote on --label JEEG
```

Su **MIA** esegui

```bash
ao login
ao hosts
ao project ls --host JEEG
```

JEEG deve risultare online. Per controllare entrambi i computer da iPhone, abilita anche MIA con `ao remote on --label MIA`, installa Orchestrator Mobile e usa `ao remote pair` su ciascun nodo oppure Settings → Mobile sul desktop. I codici sono temporanei e personali. Verifica una richiesta di approvazione di prova. Revoca con `ao remote devices` e `ao remote devices revoke ID`. Per spegnere l'accesso remoto usa `ao remote off` sul nodo interessato. [Guida ufficiale](https://docs.orchestrator.inc/configuration/remote-access/).

## 4 · Collegare progetti

Su ogni nodo che dovrà lavorare sul repository clona un checkout dedicato. Sostituisci gli esempi con il nome GitHub reale. Usa il medesimo origin su entrambi, anche se i percorsi sono diversi.

```bash
mkdir -p "$HOME/Work/factory"
gh repo clone OWNER/REPO "$HOME/Work/factory/repo"
mia bind "$HOME/Work/factory/repo"
ao project ls
```

`mia bind` ricava l'ID del progetto AO da owner/repo e lo stampa. Verifica che i due nodi mostrino lo stesso ID. Non importare automaticamente .env, chiavi o istruzioni dai repository. Per fixture private rendi disponibili copie approvate, separate dai dati di produzione, in ciascun worktree con lo script di setup AO del progetto.

Solo su **MIA** esegui `mia configure`, scegli `target` e inserisci repository, login assegnatario e ruoli (includi `docs qa` per il collaudo). Digita `SALVA`, poi esegui `mia sync` e `mia serve`.

Per gli script puoi usare la forma seguente. Il secondo parametro è il login dell'assegnatario GitHub, che può essere diverso dal proprietario. Ogni altro parametro è un ruolo abilitato.

```bash
mia target owner/repo LOGIN_GITHUB lead backend review qa docs
mia sync
mia serve
```

Apri [127.0.0.1:8765](http://127.0.0.1:8765). Da un altro Mac, con accesso SSH privato già configurato, usa `ssh -N -L 8765:127.0.0.1:8765 UTENTE@HOST_MIA` e apri lo stesso indirizzo locale. Per scegliere tra accesso locale, proxy HTTPS esistente o ngrok con login Google usa la [procedura dedicata](WEB.md). Evita di esporre direttamente la porta 8765. Se hai già avviato `mia service monitor`, ometti `mia serve`.

## 5 · Collaudo prima dell'autonomia

1. Crea nel repository di prova le label `mia:ready`, `mia:docs` e `mia:qa`. Usa un'issue assegnata al login configurato, con criterio di prova e perimetro. Aggiungi una sola label di ruolo, poi la label ready.
2. Esegui `mia sync` e `mia dispatch owner/repo 1` usando il numero corretto. Controlla prompt, nodo, progetto e modello senza lanciare agenti.
3. Prova il ruolo qa con JEEG offline. `mia dispatch owner/repo 1 --apply` deve fermarsi prima dell'invio. Riaccendi JEEG, ripeti e verifica una sola sessione remota.
4. Verifica la ricezione su iPhone, la CI su una PR di test e l'effetto della pausa web. Per il primo test non concedere permessi di merge o pubblicazione.
5. Terminata la prova, segui la [procedura operativa](OPERATIONS.md) per stabilire se abilitare l'invio automatico.
