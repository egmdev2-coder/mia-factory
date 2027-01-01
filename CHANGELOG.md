# Cronologia delle modifiche

## 0.3.2 · Monitoraggio delle organizzazioni

- GitHub App dedicata in lettura e inventario automatico con `mia org setup|connect|status|disconnect`.
- Supporto per repository come `.github`, archiviati e fork. Dashboard con indicatori di osservazione ed errori parziali.
- La scoperta non abilita incarichi. I target espliciti conservano le proprie regole. [Guida e migrazione](docs/ORGANIZATIONS.md).

## 0.3.1 · Diagnostica e accesso web

- Controlli del nodo durante il setup completo e con `mia doctor --full`.
- Verifica della sessione grafica, dello stato del daemon AO e della modalità della dashboard.
- Accesso locale predefinito, supporto per proxy HTTPS esterno e connettore ngrok opzionale con Google OAuth. [Migrazione da 0.3.0](docs/WEB.md).
- Aggiornamento manuale della dashboard e intervallo remoto di tre minuti.

## 0.3.0 · Console e distribuzione

- Installazione interattiva con piano, conferma esplicita, inventario degli strumenti e modalità solo CLI.
- `mia configure` gestisce repository, assegnatario, ruoli, capacità, nodo di esecuzione e modello.
- Registro JSONL locale con rotazione, durata, ID per operazione e filtri. Nuovi comandi `mia logs`, `--trace`, `--no-color`, `--version`.
- Supporto uvx da indice Python, licenza Apache 2.0 e verifica dei contenuti di wheel e sdist.
- Workflow manuale con controlli su CI, branch e reviewer. [Guida a PyPI](docs/PUBLISH.md).

Per passare dalla distribuzione 0.2.0 a `mia-jeeg` segui la [procedura di aggiornamento](docs/SETUP.md#aggiornare-una-cli-020-già-installata). Il registro raccoglie gli eventi dalla nuova installazione.

## 0.2.0 · Installazione da Git

Avvio da uvx senza clone locale, installazione persistente dalla stessa revisione e prove su macOS e Linux.

## 0.1.0 · Pilota

Controller locale, coda SQLite, catalogo di agenti e skill, invio mediante AO, monitoraggio GitHub e dashboard.
