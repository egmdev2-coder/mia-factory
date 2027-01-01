# Monitorare un'organizzazione GitHub

Il controller MIA può seguire tutti i repository di un'organizzazione su GitHub.com tramite una GitHub App dedicata. L'inventario viene riletto a ogni sincronizzazione, inclusi repository privati, fork, archiviati e nomi come `.github`. I repository nuovi compaiono al ciclo successivo. Quelli rimossi o trasferiti escono dal monitoraggio. Un trasferimento non cancella i backup precedenti.

La dashboard mostra nomi dei repository, numeri e titoli delle issue aperte, numeri delle PR aperte e stato delle ultime 15 esecuzioni Actions per repository. Prima di collegare un'organizzazione verifica che queste informazioni possano essere visibili anche tramite il provider web configurato. Con accesso remoto prova il rifiuto di un'identità diversa da quella autorizzata. Se sei in dubbio esegui `mia access stop`.

## 1. Prepara il controller

Usa MIA dalla 0.3.2. Sul Mac dedicato, nella sessione dell'utente del controller, imposta il nome reale dell'organizzazione. Usa lo stesso valore in tutti i comandi.

```bash
ORG=example
mia org setup "$ORG"
```

Per aggiornare un controller 0.3.1 in modalità monitor con ngrok, conserva prima un backup privato. Usa il profilo esistente. Sostituisci SHA con la revisione completa verificata. La dashboard sarà temporaneamente irraggiungibile. AO resta attivo.

```bash
SRC="git+https://github.com/egmdev2-coder/mia-factory.git@SHA"
mia access stop &&
mia service stop &&
uvx --refresh --from "$SRC" mia setup mia --profile data-platform --cli-only --apply &&
mia service monitor &&
mia access start
```

Con il solo accesso locale ometti entrambi i comandi `mia access`. Con proxy esterno disabilita prima l'inoltro e ripristinalo dopo la verifica locale. In caso di interruzione verifica `mia --version` e `mia service status`. Riparti dal passo fallito e mantieni chiuso l'accesso remoto fino al ripristino del monitor.

## 2. Crea e installa la GitHub App

Apri l'URL proposto da `mia org setup` con l'account autorizzato a gestire le app dell'organizzazione. Il comando prepara una cartella privata locale e non esegue operazioni su GitHub. Se l'app esiste già, verifica la sua configurazione.

- Seleziona **Only on this account**. Lascia disattivati webhook e autorizzazione OAuth all'installazione. Non servono URL di callback, sottoscrizioni a eventi o un client secret.
- In **Repository permissions** richiedi solo **Actions**, **Issues**, **Pull requests** e **Metadata** in lettura. Non richiedere Contents, permessi di organizzazione o scrittura. Usa un'app distinta per ogni organizzazione.
- Seleziona **Create GitHub App**, poi **Install App**, il proprietario corretto e **All repositories**. Conferma l'installazione. Una selezione parziale viene rifiutata dal controller.
- In **General** individua il **Client ID**. In **Private keys** genera una chiave dedicata. Custodisci il PEM come una password. Evita chat, repository, directory sincronizzate e terminali registrati.

## 3. Collega l'app

Sul controller salva la chiave nel percorso stampato dal setup. Se hai scaricato la chiave sulla workstation, puoi trasferirla dalla workstation con il seguente esempio. Sostituisci i tre valori con il file esatto, la destinazione SSH già verificata e il percorso assoluto restituito dal setup. Non sovrascrivere una chiave esistente.

```bash
chmod 600 "$HOME/Downloads/example.private-key.pem"
scp "$HOME/Downloads/example.private-key.pem" user@controller:/Users/user/.config/mia-factory/github/example.pem
```

Sul controller, come utente del servizio, controlla proprietario e permessi (0700 per la directory, 0600 per il PEM). La firma usa OpenSSL di sistema. Esegui i seguenti comandi e inserisci il Client ID al prompt. Prima di digitare SALVA confronta il totale rilevato con l'inventario dell'organizzazione.

```bash
mia org connect "$ORG"
mia sync >/dev/null && mia org status "$ORG"
```

In alternativa attendi il ciclo del servizio e usa solo `mia org status "$ORG"`. Verifica `ts` recente, `error` nullo, `monitored` e `failures` a zero per gli errori. Se esistono target espliciti nello stesso perimetro, somma questi al conteggio in osservazione. Il comando di stato non elenca nomi o titoli. In caso di errore usa `mia status` in locale. Il suo output può contenere dati privati.

## Politiche, ripristino e revoca

Il controller ottiene un token di installazione temporaneo per ciclo e lo usa in memoria solo verso api.github.com. L'unico POST del modulo riguarda la creazione del token. Non servono un login personale gh, cloni o un account su JEEG per il monitoraggio. Il modulo non passa le chiavi ai processi AO. Chi può eseguire codice con l'utente del controller può comunque leggere il PEM. Isola i worker. Il backup portabile esclude il PEM ma contiene gli snapshot locali. Al ripristino gli snapshot sono azzerati. Ripristina la chiave separatamente o generane una nuova.

I repository scoperti non autorizzano dispatch, retry, merge o release. I target configurati tramite `mia target` o `mia configure` rimangono separati, hanno precedenza e continuano a usare gh con le proprie autorizzazioni. I nomi di organizzazione e i repository sono normalizzati in minuscolo. Non registrare target espliciti per il solo monitoraggio.

Un errore di inventario nasconde i dati del ciclo precedente. Se una fonte fallisce, le altre restano visibili con avviso di sincronizzazione incompleta. Il controller salta i nuovi invii automatici nel ciclo incompleto. Per una flotta grande valuta i limiti API prima dell'attivazione. Ogni ciclo richiede almeno due letture per repository oltre ad autenticazione, inventario e paginazione. Il polling predefinito riparte 180 secondi dopo la fine del ciclo. Per modulare la frequenza in primo piano usa `mia serve --interval 600` con il servizio fermo.

Per rimuovere l'organizzazione usa `mia org disconnect "$ORG"` e conferma con SALVA. I target espliciti non vengono modificati. Per revocare l'accesso effettivo disinstalla l'app e revoca la chiave su GitHub. Rimuovi le copie locali del PEM quando non servono più. Se cambia l'ID dell'installazione ripeti il collegamento.

Verifiche automatiche con dati sintetici e firma locale. L'installazione sull'organizzazione e il confronto dei conteggi richiedono la sessione autorizzata del proprietario.

Riferimenti GitHub · [Registrazione](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-using-url-parameters) · [Token di installazione](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app) · [Inventario](https://docs.github.com/en/rest/apps/installations)
