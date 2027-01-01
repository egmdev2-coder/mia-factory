# Console e tracciamento

## Setup interattivo

Da un terminale esegui `uvx --from git+https://github.com/egmdev2-coder/mia-factory.git mia setup`. Per scegliere usa il numero oppure la parola evidenziata. Invio seleziona il valore tra parentesi quadre. Digita `:q` per uscire prima della conferma. La modalità `--no-color` e la variabile `NO_COLOR` disabilitano i colori. In uno script specifica sempre il nodo.

1. **Nodo.** Seleziona `mia` sul controller e `jeeg` sull'esecutore. La console riprende nodo e profilo se esistono già.
2. **Profilo.** `data-platform` abilita 14 ruoli selezionabili. `minimal` ne abilita 5. Per provare configurazioni diverse usa directory MIA_HOME distinte.
3. **Componenti.** `full` prepara i client locali su macOS ARM. `cli` installa solo i comandi e il profilo. La presenza dei binari non verifica l'autenticazione.
4. **Piano.** Controlla origine, profilo e cartella. Solo `INSTALLA` avvia il setup. Una volta avviato, interrompere non annulla le installazioni già completate.

Per un setup ripetibile e non interattivo usa `setup mia --profile minimal --cli-only --apply`. I flag globali precedono il comando. Se la shell non trova `mia`, aggiungi la directory restituita da `uv tool dir --bin` al PATH.

## Verifica del nodo

`mia doctor` conserva la risposta JSON dei percorsi. Il setup completo esegue anche `mia doctor --full`. Questo comando controlla piattaforma, sessione grafica, Homebrew, versioni, build AO, servizio e dashboard sul controller. Dopo un primo errore riprova una sola volta Claude. Per GitHub con target espliciti o senza organizzazioni esegue `gh api user` senza riportare il login, i token o l'output grezzo. I controlli indicano problemi da esaminare, senza attestare le quote dei provider o i permessi sui singoli repository. Un avviso non rende fallita l'installazione. Usa `mia doctor --full --json` per automazioni e verifica i campi `ok`.

`mia service ao-install` controlla la sessione grafica di macOS, mantiene un servizio già pronto e si ferma in caso di stato ambiguo. `mia service monitor` e `mia service auto` verificano anche la modalità restituita dalla dashboard. Per il telefono vedi [Web e mobile](WEB.md).

## GitHub App per tutta l’organizzazione

Per la sola osservazione segui la [procedura GitHub completa](ORGANIZATIONS.md), inclusi [permessi](ORGANIZATIONS.md#permessi) e [installazione](ORGANIZATIONS.md#4-installazione). Usa `mia org setup NOME`, poi `mia org connect NOME` e `mia org status NOME`. Per rimuovere il collegamento locale usa `mia org disconnect NOME`. La revoca su GitHub è separata.

Se usi solo organizzazioni, `mia doctor --full` controlla la presenza delle chiavi locali. La sincronizzazione effettiva si verifica con `mia org status NOME`. Il login gh serve per i target espliciti.

## Configurazione in tre passaggi

Sul controller MIA esegui `mia configure` una volta per sezione. Se il controller esegue task in automatico, sospendi prima gli invii con `mia pause`. I task già partiti continuano a lavorare.

| Sezione | Scelte | Prova |
| --- | --- | --- |
| target | owner/repo, login dell'assegnatario, ruoli separati da spazi | `mia sync` e `mia status` |
| fleet | Da 1 a 8 incarichi per nodo. Parti con 1 su ciascun Mac. | `mia status` |
| route | Ruolo, nodo, ID del modello effettivamente disponibile nel provider. Il valore `-` ripristina il default di AO. | `mia dispatch owner/repo 42` senza --apply |

Controlla il riepilogo e digita `SALVA`. Modificare un target preserva la sua lista CI e le impostazioni di riconciliazione. Il cambio di modello non modifica il provider del ruolo. Il programma non crea label, cloni, token o account. Se il file cambia durante la procedura, ripeti l'operazione.

## Log strutturati

Il registro si trova in `$MIA_HOME/logs/factory.jsonl`, per impostazione iniziale `~/.config/mia-factory/logs/factory.jsonl`. Il programma ruota il file a 2 MiB e conserva quattro copie oltre al file attivo. I processi coordinano la scrittura con un lock. I nuovi file sono privati, con permessi 0600. Se il registro non è scrivibile il processo segnala il problema su stderr e continua.

```bash
mia --trace sync
mia logs -n 50
mia logs -f --level warning
mia logs --trace-id 1ab23cd45ef67890 --json
mia --trace serve
```

Sostituisci l'ID di esempio con quello della tua esecuzione. Il livello è una soglia tra debug, info, warning ed error. Il formato JSON contiene timestamp UTC, ID di correlazione, severità, evento e campi tecnici come durata in millisecondi, tool, ruolo, nodo o numero issue. Per correlare un repository usa il codice progetto stampato da `mia bind`. Ogni ciclo di polling ha il proprio ID. Le anteprime non creano il registro.

Il flag `--trace` aggiunge eventi di debug e li mostra anche su stderr. Il registro strutturato esclude testo delle issue, prompt, note, argv completi, output dei provider, variabili di ambiente ed errori testuali. I comandi interattivi, le schermate di AO, le risposte di `mia status`, il database e gli eventuali log di launchd possono contenere dati privati. Non pubblicarli. Il registro operativo è locale e modificabile, non è una prova di audit immutabile.

### Se qualcosa si ferma

- `sync.incomplete` indica accesso o risposta GitHub da verificare. Controlla `gh auth status`, poi esegui `mia --trace sync`.
- `queue.wait` indica un incarico rinviato. Controlla i posti occupati, `ao hosts` e `ao project ls --host JEEG`.
- `ao.dispatch.failed` dopo `queue.reserved` può indicare che il worker sia già partito. Controlla AO e `mia history owner/repo 42` prima di riaccodare.
- La pausa web compare come `web.pause`. Verifica lo stato con `mia status` e riattiva soltanto quando il problema è risolto.
