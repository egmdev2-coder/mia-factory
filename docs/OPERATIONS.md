# Operazioni e continuità

## Ingresso e priorità

1. Crea una issue madre per il risultato di prodotto e una sotto-issue in ogni repository. Esplicita dipendenze GitHub **blocked by**, criterio di prova, file autorizzati, costo massimo e condizioni di arresto. Mantieni i vincoli preesistenti di ciascun progetto. Il controller non interpreta fogli esterni o dipendenze in testo libero.
2. Assegna ogni issue all'utente configurato. Solo persone autorizzate devono poter assegnare e applicare le label. Aggiungi un ruolo come `mia:backend` e infine `mia:ready`. La label `priority:high` dà precedenza fra le issue pronte nello stesso repository. A parità prevale il numero crescente. Usa le dipendenze per esprimere l'ordine vincolante.
3. Il controller legge tutte le pagine di issue e PR aperte e le ultime 15 run di Actions per repository. Non monitora l'intera organizzazione indiscriminatamente. Aggiungi ogni repository esplicitamente con `mia target`. Non attivare contemporaneamente l'intake GitHub nativo di AO sugli stessi task.
4. Una singola issue seleziona un solo ruolo. Usa sotto-issue distinte per gli altri ruoli, o trasferisci la stessa solo dopo aver verificato la chiusura del worker. La sessione AO è associata alla issue. Le correzioni automatiche di CI e dei feedback idonei si configurano in [AO](https://docs.orchestrator.inc/guides/reactions/). Alcuni commenti bot sono filtrati. Usa check espliciti come criteri GitHub.

## Sessione e riconciliazione

```bash
mia sync
mia status
mia dispatch owner/repo 42
mia dispatch owner/repo 42 --apply
mia history owner/repo 42
mia pause
mia resume
```

Una sola issue in corso per repository e inizialmente una per nodo. I limiti riguardano le sessioni create dal controller. Il polling predefinito dura 180 secondi fra cicli. La sincronizzazione incompleta blocca l'intero ciclo automatico. I dati più vecchi di 10 minuti non consentono l'invio. Un errore di disponibilità nel controllo preliminare non occupa il posto. La dashboard mostra l'ultimo rinvio.

| Stato | Significato | Azione |
| --- | --- | --- |
| backlog | Fuori filtro | Verifica responsabile, label e ruolo |
| blocked | Dipendenza aperta | Attendi l'esito della dipendenza |
| ready | Idonea alla selezione | Simula prima di inviare |
| uncertain | Prenotazione salvata, avvio in corso o esito ignoto | Controlla AO prima di qualunque reinvio |
| sent | AO ha accettato il comando | Segui la sessione e la PR su AO |
| done | Posto liberato e ID conservato | Verifica separatamente l'accettazione di prodotto |

Per le issue inviate, il controller cerca una chiusura completed associata al commit esatto di una PR unita nello stesso repository. In assenza di prova (incluso un merge cross-repo) conserva il posto. Disabilita la riconciliazione con `reconcile_merged: false` nel target. Una sessione di sola analisi senza PR richiede riconciliazione manuale. Un task già done non riparte se riaperto. Usa una nuova issue per una correzione.

Dopo aver verificato che il worker abbia terminato, libera il posto con una nota oppure prepara il passaggio ad altro ruolo. Per un passaggio metti in pausa, modifica la label di ruolo su GitHub, aggiorna la nota, sincronizza e verifica il piano. L'ultima nota requeue entra nel prompt seguente. Non inserire mai segreti.

```bash
mia resolve owner/repo 42 done --note 'PR 78, SHA e test verificati. Collaudo di prodotto separato.'
# In alternativa, solo se la sessione precedente è terminata
mia resolve owner/repo 42 requeue --note 'Verificare il caso limite documentato nella PR 78.'
```

## Esecuzione continuativa

`mia serve` avvia monitoraggio e dashboard. `mia serve --auto` consente l'avvio di worker e il consumo delle quote. Esegui **una sola istanza** sul server. Dopo la prova in primo piano puoi fermarla con Ctrl+C e usare il LaunchAgent dal clone.

```bash
bash scripts/service.sh monitor
bash scripts/service.sh status
# Solo dopo il collaudo
bash scripts/service.sh auto
bash scripts/service.sh stop
```

Il comando stop scarica il servizio dalla sessione corrente. Per disinstallarlo rimuovi anche `~/Library/LaunchAgents/local.mia.factory.plist` dopo lo stop. Per AO usa `ao service uninstall`. La pausa persistente non interrompe le sessioni già partite. Fermale in AO e revoca i permessi a monte in emergenza. Il servizio non importa token dalla shell. Usa il portachiavi della sessione e verifica `mia sync` dalla dashboard dopo il login. Tieni sotto controllo i log privati in MIA_HOME.

## CI, retry e confine dei rilasci

Configura su GitHub i ruleset del branch principale, check obbligatori, review indipendente e workflow protetti. Per modifiche a basso rischio, l'eventuale auto-merge è una decisione esterna su GitHub, da applicare dopo una simulazione del diff e delle policy. Questo controller non abilita auto-merge e non chiama API di release.

Il comando retry è facoltativo e disabilitato finché `ci` è vuoto. Nel target puoi registrare esclusivamente il percorso di un workflow di soli test e il suo **Git blob SHA** di 40 cifre esadecimali. Ricavalo con `git rev-parse HEAD:.github/workflows/test.yml` da un commit verificato. Esamina anche job riutilizzabili, trigger a cascata, dipendenze e segreti prima di abilitarlo. Non inserire pipeline con pubblicazione, deploy, rilascio indiretto o accesso a credenziali di produzione.

```bash
mia retry-ci owner/repo 12345678
# Dopo verifica, con MIA_CI_TOKEN temporaneo e limitato al repository di test
mia retry-ci owner/repo 12345678 --apply
```

Viene richiesto esclusivamente il rerun dei job falliti al primo tentativo di una run pull_request interna, su una sola PR aperta con SHA corrente e workflow ammesso sia in base sia in testa. GitHub può rieseguire job dipendenti. Il token temporaneo richiede Actions write. Non esportarlo nell'ambiente del daemon. Nessun workflow_dispatch generico. Riferimenti [GitHub Actions](https://docs.github.com/en/rest/actions/workflow-runs) e [sicurezza dei workflow](https://docs.github.com/en/actions/reference/security/secure-use).

## Sostituire il computer

- Fai `mia pause`, verifica le sessioni in corso, annota PR e SHA e interrompi il controller precedente. Non lasciare due MIA attivi.
- Crea una copia privata con `uv run --no-project --python 3.12 scripts/backup.py export "$HOME/mia-backup"`. Proteggi il file system e trasferisci la cartella su canale sicuro. Contiene titoli, configurazione, note e registro locale in chiaro. Esclude login, clone, fixture, database di AO e conversazioni.
- Sul nuovo Mac clona la stessa revisione della factory. **Prima** di inizializzare il nuovo profilo, con uv disponibile, esegui `uv run --no-project --python 3.12 scripts/backup.py restore "$HOME/mia-backup"`. La destinazione deve essere nuova o vuota. Se il profilo esiste già usa una nuova cartella privata con MIA_HOME esplicito.
- Ripeti setup sullo stesso tipo di nodo, login, pairing e bind. Il ripristino mette la coda in pausa e elimina gli snapshot vecchi. Esegui `mia sync`, verifica gli stati sent e uncertain, poi `mia resume`. I worktree non pubblicati e le conversazioni AO non migrano con questa procedura.
