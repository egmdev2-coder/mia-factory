# MIA Factory

**Multi agent Intelligence Architecture** · Una coda locale per coordinare progetti GitHub con [Agent Orchestrator](https://orchestrator.inc/).

MIA controlla le issue autorizzate e assegna il lavoro a sessioni AO locali o remote. JEEG esegue i task che richiedono un ambiente di sviluppo più capiente. GitHub gestisce review, controlli, merge e rilasci. Il controller non offre comandi di deploy, push, tag o merge.

> **Stato 0.1.0 · pilota.** Avvio in sola osservazione. L'invio automatico è esplicito. Prima di abilitarlo collauda le due macchine con un repository di prova. Il progetto non contiene dati di clienti, elenchi di repository privati o credenziali.

## Avvio rapido

Su ciascun Mac, con Homebrew e gli strumenti da riga di comando Apple già installati, scegli un solo nodo. La prima esecuzione senza `--apply` mostra il piano.

```bash
git clone https://github.com/egmdev2-coder/mia-factory.git
cd mia-factory
bash scripts/setup.sh mia
bash scripts/setup.sh mia --apply
```

Sul Mac destinato al lavoro remoto usa invece `bash scripts/setup.sh jeeg --apply`. Non avviare due controller. Completa [autenticazione e abbinamento](docs/SETUP.md) prima di assegnare le prime issue.

Per vedere il catalogo o usare la CLI senza installarla stabilmente, con uv disponibile, dalla radice del clone esegui

```bash
uvx --from . mia catalog
uvx --from . mia doctor
```

Per eseguire una revisione immutabile senza clone, sostituisci `COMMIT_SHA` con lo SHA del commit approvato. Le CLI esterne restano prerequisiti separati.

```bash
uvx --from 'git+https://github.com/egmdev2-coder/mia-factory.git@COMMIT_SHA' mia doctor
```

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
