# Cronologia delle modifiche

## 0.3.0 · Console e distribuzione

- Installazione interattiva con piano, conferma esplicita, inventario degli strumenti e modalità solo CLI.
- `mia configure` gestisce repository, assegnatario, ruoli, capacità, nodo di esecuzione e modello.
- Registro JSONL locale con rotazione, durata, ID per operazione e filtri. Nuovi comandi `mia logs`, `--trace`, `--no-color`, `--version`.
- Supporto uvx da indice Python, licenza Apache 2.0 e verifica dei contenuti di wheel e sdist.
- Workflow manuale con controlli su CI, branch e reviewer. [Guida a PyPI](docs/PUBLISH.md).

Per aggiornare da 0.2.0 salva una copia privata di MIA_HOME, ferma il servizio, ripeti il setup conservando nodo e profilo, poi verifica `mia doctor` e riavvia in osservazione. Il registro raccoglie gli eventi dalla nuova installazione.

## 0.2.0 · Installazione da Git

Avvio da uvx senza clone locale, installazione persistente dalla stessa revisione e prove su macOS e Linux.

## 0.1.0 · Pilota

Controller locale, coda SQLite, catalogo di agenti e skill, invio mediante AO, monitoraggio GitHub e dashboard.
