# MIA Factory

**Multi agent Intelligence Architecture** · Una coda locale per coordinare progetti GitHub con [Agent Orchestrator](https://orchestrator.inc/).

MIA controlla le issue autorizzate e assegna il lavoro a sessioni AO locali o remote. JEEG esegue i task che richiedono un ambiente di sviluppo più capiente. GitHub gestisce review, controlli, merge e rilasci. Il controller non offre comandi di deploy, push, tag o merge.

> **Stato 0.2.0 · pilota.** Avvio in sola osservazione. L'invio automatico è esplicito. Prima di abilitarlo collauda le due macchine con un repository di prova. Il progetto non contiene dati di clienti, elenchi di repository privati o credenziali.

## Avvio rapido con uvx

Prerequisiti per il setup completo su Mac Apple Silicon: Git, Homebrew e uv (include uvx). Se manca uv esegui `brew install uv`. Per una prova puoi eseguire il piano senza `--apply`. Non occorre clonare il repository.

```bash
uvx --from git+https://github.com/egmdev2-coder/mia-factory.git mia setup mia
```

Per l'installazione esegui **solo il comando del nodo interessato**.

**MIA · server**

```bash
uvx --from git+https://github.com/egmdev2-coder/mia-factory.git mia setup mia --apply
```

**JEEG · worker**

```bash
uvx --from git+https://github.com/egmdev2-coder/mia-factory.git mia setup jeeg --apply
```

Il piano mostra l'origine con SHA. Per replicare la stessa versione su entrambi i Mac usa nel comando l'URL completo di `@SHA` restituito dal piano. L'installazione persistente usa quel commit. Le versioni dei tool esterni possono cambiare. L'opzione `--cli-only --apply` installa solo la CLI e inizializza il profilo, utile per il collaudo senza agenti.

Il pacchetto arriva da GitHub con `--from`. Non è stata pubblicata una versione su PyPI. Dopo il setup usa `mia doctor` e completa [login, abbinamento e registrazione dei progetti](docs/SETUP.md). Il setup non abilita tunnel né avvia worker. Per un clone esistente rimane disponibile `bash scripts/setup.sh mia --apply`.

## Componenti

| Componente | Responsabilità |
| --- | --- |
| MIA · Mac di controllo | SQLite, lettura GitHub, coda persistente, analisi e lavoro leggero. Un incarico contemporaneo iniziale. |
| JEEG · Mac di esecuzione | Worktree AO, frontend, browser, test end-to-end, attività dati più pesanti. Un incarico contemporaneo iniziale. |
| AO | Esecuzione degli agenti, sessioni, worktree e gestione del feedback su PR. |
| GitHub | Issue, dipendenze, PR, check, protezioni e pipeline. |
| Web | Stato per nodo, backlog, PR, esiti delle ultime 15 run per repository, pausa e ripresa degli invii. |
| Telefono | Orchestrator Mobile per sessioni e richieste di autorizzazione. GitHub Mobile per PR e check. |

## Percorsi

- [Preparazione dei Mac, AO e abbinamento iPhone](docs/SETUP.md)
- [Ruoli, skill, modelli e MCP](docs/AGENTS.md)
- [Coda, priorità, recupero, CI e sostituzione di un Mac](docs/OPERATIONS.md)
- [Architettura, sicurezza e limiti](docs/ARCHITECTURE.md)
- [Catalogo macchina](mia/catalog.json) · [Registro MCP](mia/mcp.json) · [Test](tests/test_mia.py)

## Verifica locale

```bash
bash scripts/check.sh
```

La suite usa Python 3.11+ senza dipendenze runtime esterne, GitHub e AO simulati e un server HTTP locale su porta effimera. La CI verifica anche l'installazione del pacchetto. Nessun test necessita di token, account AI, connessioni cloud o spesa a consumo.
