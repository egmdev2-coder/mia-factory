# Contribuire a MIA Factory

- Rispetta il confine del controller. Nessun comando per pubblicare, rilasciare, effettuare merge, scrivere in produzione o avviare workflow arbitrari.
- Usa fixture sintetiche. Non versionare dati dei target, note operative private, credenziali, inventari di utenti o endpoint riservati.
- Conserva la modalità di osservazione iniziale. I comandi che avviano agenti o richiedono retry devono restare espliciti e verificabili.
- Ogni cambiamento al routing porta un test per offline, ripetizione della richiesta e rifiuto. Esegui `bash scripts/check.sh` prima della PR.
- Se cambia un'interfaccia, aggiorna docs e verifica l'installazione in un profilo temporaneo. Documenta separatamente le verifiche reali e quelle con simulatori.
- Quando un collaudo manuale rivela un passaggio ripetibile, aggiungi un controllo, un test e la procedura di recupero. Le integrazioni di rete restano opzionali. Mantieni il comportamento locale senza installazioni aggiuntive e verifica la revoca dell'accesso.
