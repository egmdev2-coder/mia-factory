# MIA Factory

**Multi agent Intelligence Architecture** · Una coda GitHub, due Mac, una console.

[![Factory checks](https://github.com/egmdev2-coder/mia-factory/actions/workflows/checks.yml/badge.svg)](https://github.com/egmdev2-coder/mia-factory/actions/workflows/checks.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-215d93)](https://github.com/egmdev2-coder/mia-factory/blob/main/pyproject.toml)
[![License](https://img.shields.io/badge/license-Apache%202.0-0a7763)](https://github.com/egmdev2-coder/mia-factory/blob/main/LICENSE)

MIA seleziona le issue assegnate e pronte, controlla le dipendenze e avvia sessioni di [Agent Orchestrator](https://orchestrator.inc/) sul nodo previsto. Ogni sessione riceve ruolo, skill e istruzioni di verifica. Da terminale o browser puoi seguire la coda e sospendere i nuovi invii. GitHub gestisce PR, controlli, merge e rilasci.

**0.3.2 · pilota su GitHub.** Avvio in osservazione. Il setup non abilita connessioni remote, login, spese API o invio automatico. I client AI usano i rispettivi account e limiti.

[Setup guidato](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/SETUP.md) · [GitHub App e permessi](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/ORGANIZATIONS.md#permessi) · [Console e log](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/CONSOLE.md) · [Agenti e MCP](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/AGENTS.md) · [Operazioni](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/OPERATIONS.md) · [Pubblicazione](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/PUBLISH.md)

## 1. Avvia il setup

Per il setup completo servono macOS Apple Silicon, Git, [Homebrew](https://brew.sh/) e [uv](https://docs.astral.sh/uv/). Se manca uv, installalo con `brew install uv`. Per una prova isolata è disponibile anche la sola CLI. Non serve clonare il repository.

Hai già installato la versione 0.2.0? Segui prima la [procedura di aggiornamento](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/SETUP.md#aggiornare-una-cli-020-già-installata).

**Da GitHub** · esegui su ogni Mac da un terminale interattivo.

```bash
uvx --from git+https://github.com/egmdev2-coder/mia-factory.git mia setup
```

**Da PyPI** · la distribuzione Python si chiama `mia-jeeg`. Il comando installato resta `mia`. Usa questa forma solo dopo aver verificato che la versione 0.3.0 sia pubblicata dal workflow di questo repository. Il nome da solo non certifica l'origine del pacchetto.

```bash
uvx mia-jeeg@0.3.0 setup
```

La console elenca gli strumenti presenti, chiede nodo, profilo e componenti e mostra il piano. Digita **INSTALLA** per confermare. Invio sulla conferma annulla. Con `:q` esci prima di scrivere. Per terminali senza colori usa `--no-color` prima del sottocomando.

| Nodo | Scelta consigliata | Responsabilità |
| --- | --- | --- |
| MIA · Mac sempre acceso | `mia` · `data-platform` · `full` | Unico controller, coda SQLite, analisi, sviluppo leggero e dashboard |
| JEEG · workstation | `jeeg` · `data-platform` · `full` | Browser, frontend, controlli end-to-end, lavoro dati più pesante |
| Prova senza provider | `cli` | CLI persistente e configurazione in un profilo locale |

**Per gli script** · con il nome del nodo il comando è non interattivo. Senza `--apply` stampa soltanto il piano. Usa lo stesso URL completo di `@SHA` restituito dal piano per replicare la revisione su più macchine.

```bash
SRC=git+https://github.com/egmdev2-coder/mia-factory.git
uvx --from "$SRC" mia setup mia
uvx --from "$SRC" mia setup jeeg --cli-only
```

Il setup completo installa con uv la CLI persistente e prepara le CLI mancanti di AO, GitHub, Claude Code, Codex e Antigravity. Per aggiornare in modo controllato conserva un backup e ripeti il setup con la nuova revisione. Un profilo esistente viene conservato.

### Monitoraggio di tutti i repository di un’organizzazione

Dalla versione 0.3.2 sul controller usa `mia org setup NOME` per preparare una GitHub App privata in lettura. Dopo l’installazione su tutti i repository, `mia org connect NOME` attiva l’inventario dinamico. La dashboard segue anche i repository futuri. Solo i target espliciti possono ricevere incarichi. Per il solo monitoraggio puoi saltare login gh, cloni e binding AO. [Configurazione e aggiornamento dalla 0.3.1](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/ORGANIZATIONS.md).

### Dalla versione 0.3.1 su GitHub

Il setup completo esegue `mia doctor --full`. Puoi usare `mia service ao-install` per il servizio di Orchestrator su entrambi i Mac. Sul controller avvia `mia service monitor` oppure `mia serve` in primo piano. Usa un solo controller.

La dashboard funziona in locale senza servizi aggiuntivi. Per browser e telefono puoi scegliere un reverse proxy HTTPS già gestito oppure ngrok con login Google. Consulta [Web e mobile](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/WEB.md). Il wizard propone `local` come scelta iniziale. I comandi `mia access` richiedono la versione aggiornata. Chi usa la 0.3.0 può aggiornare il controller già in osservazione con il wizard.

```bash
uvx --refresh --from git+https://github.com/egmdev2-coder/mia-factory.git mia access onboard
```

## 2. Collega i nodi

Verifica i binari con `mia doctor`. Completa i login e l'abbinamento descritti nella [guida ai Mac e all'iPhone](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/SETUP.md). Registra lo stesso repository su entrambi i nodi. Usa un clone dedicato per nodo.

```bash
mia bind "$HOME/Work/factory/repo"
```

Solo sul controller MIA scegli i repository, il login assegnatario e i ruoli con la procedura guidata. Parti da un progetto di prova.

```bash
mia configure
mia sync
mia status
```

Se il servizio non è già attivo, esegui `mia serve`. Apri [la dashboard locale](http://127.0.0.1:8765). Per un invio servono un assegnatario abilitato, `mia:ready`, una sola label di ruolo come `mia:docs` e nessuna dipendenza GitHub aperta. Un nodo irraggiungibile lascia il lavoro in coda. Non abilitare l'intake parallelo di AO sugli stessi task.

## 3. Controlla il lavoro

| Operazione | Comando |
| --- | --- |
| Ispeziona ruoli e skill | `mia catalog` |
| Anteprima di un incarico | `mia dispatch owner/repo 42` |
| Invia esplicitamente | `mia dispatch owner/repo 42 --apply` |
| Segui gli eventi | `mia logs -f` |
| Diagnostica con tempi e ID | `mia --trace sync` |
| Rileggi una singola operazione | `mia logs --trace-id ID --json` |
| Sospendi o riprendi nuovi invii | `mia pause` · `mia resume` |
| Servizio in sola osservazione | `mia service monitor` |

L'invio continuo richiede `mia serve --auto` o `mia service auto`. Un solo processo di controllo su MIA. Prima di attivarlo verifica permessi, credenziali, isolamento dei worker e [come recuperare un invio incerto](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/OPERATIONS.md).

## 4. Sicurezza e distribuzione

- Conserva configurazione, note e log in `~/.config/mia-factory` oppure imposta `MIA_HOME` su una cartella privata fuori da Git. Non inserire mai token nei prompt.
- Il controller non esegue deploy, tag o merge. Il retry della CI è limitato a workflow di test autorizzati e richiede conferma esplicita. Le regole dei provider e i permessi GitHub devono limitare anche i singoli agenti.
- La pubblicazione del pacchetto MIA richiede una procedura separata su GitHub Actions. Un push o un merge ordinario non pubblica su PyPI. [Procedura di rilascio](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/PUBLISH.md).
- [Architettura e limiti](https://github.com/egmdev2-coder/mia-factory/blob/main/docs/ARCHITECTURE.md) · [Cronologia modifiche](https://github.com/egmdev2-coder/mia-factory/blob/main/CHANGELOG.md) · [Apache 2.0](https://github.com/egmdev2-coder/mia-factory/blob/main/LICENSE).

## Contribuire

Dal clone con Python 3.11+ e uv, esegui i controlli locali. Node abilita anche il test del renderer. I test usano dati sintetici e directory temporanee.

```bash
bash scripts/check.sh
bash scripts/test-index.sh
bash scripts/test-uvx.sh
```

La CI aggiunge il test da GitHub su macOS 15 ARM64 e Linux, il rendering in Chrome e la verifica di wheel e distribuzione sorgente. Il collaudo dei login, di AO e delle operazioni reali sui Mac resta separato.
