# Contribuire a MIA Factory

- Rispetta il confine del controller. Nessun comando per pubblicare, rilasciare, effettuare merge, scrivere in produzione o avviare workflow arbitrari.
- Usa fixture sintetiche. Non versionare dati dei target, note operative private, credenziali, inventari di utenti o endpoint riservati.
- Conserva la modalità di osservazione iniziale. I comandi che avviano agenti o richiedono retry devono restare espliciti e verificabili.
- Ogni cambiamento al routing porta un test per offline, ripetizione della richiesta e rifiuto. Esegui `bash scripts/check.sh` prima della PR.
- Se cambia un'interfaccia, aggiorna docs e verifica l'installazione in un profilo temporaneo. Documenta separatamente le verifiche reali e quelle con simulatori.
