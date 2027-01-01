# GitHub App privata per monitorare un’organizzazione

**Obiettivo** — Seguire tutti i repository attuali e futuri di un’organizzazione GitHub.com da MIA 0.3.2 o successiva. La dashboard mostra le issue aperte con titolo, i numeri delle PR aperte e le ultime 15 esecuzioni Actions per repository. Include privati, fork, archiviati e `.github`.

**Se hai già creato l’app**, passa al [controllo dei permessi](#permessi) e poi all’[installazione](#4-installazione). La registrazione e l’installazione su GitHub sono due passaggi distinti.

| Dove | Cosa fai |
| --- | --- |
| Workstation con GitHub CLI | Verifichi l’organizzazione e conti i repository |
| Browser | Registri e installi la GitHub App privata |
| Controller MIA | Prepari la cartella della chiave, colleghi l’app e verifichi il monitoraggio |
| Worker JEEG | Nessuna configurazione per la sola osservazione |

Usa un’app distinta per ciascuna organizzazione. I repository personali, anche se amministrati dallo stesso account, restano fuori da questo inventario. Sostituisci `example` con il login dell’organizzazione, in minuscolo. Le variabili impostate sulla workstation non passano alla sessione SSH.

## 1. Verifica il proprietario

Sulla workstation, con l’account GitHub che gestisce l’organizzazione, puoi eseguire questi controlli facoltativi. L’ultimo comando usa Python 3 e conta i repository visibili all’account su tutte le pagine.

```bash
ORG=example
gh api user --jq .login
gh api "user/memberships/orgs/$ORG" --jq '[.state,.role] | @tsv'
gh api --paginate --slurp "orgs/$ORG/repos?type=all&per_page=100" |
  python3 -c 'import json,sys; print(sum(map(len,json.load(sys.stdin))))'
```

`active admin` indica un proprietario attivo dell’organizzazione. Il permesso ADMIN su un singolo repository non basta a dimostrarlo. Se non puoi registrare o installare l’app, coinvolgi il proprietario. Per confrontare i totali usa un account con visibilità completa, inclusi i repository privati.

## 2. Prepara MIA

Sul controller esegui `mia --version`. Se usi la 0.3.1 segui prima l’[aggiornamento del controller](#aggiornamento). Sul Mac dedicato, con l’utente del servizio, esegui i comandi seguenti.

```bash
ORG=example
mia org setup "$ORG"
```

Il comando prepara la directory privata e stampa un URL di registrazione precompilato e il percorso previsto per la chiave. Non crea risorse su GitHub. Conserva il percorso per il passaggio 5.

## 3. Registra la GitHub App

Apri nel browser l’URL proposto da MIA oppure vai su **Your organizations → organizzazione → Settings → Developer settings → GitHub Apps → New GitHub App**. Se l’app esiste già scegli **Edit**. Verifica che il proprietario sia l’organizzazione.

| Campo nel modulo | Valore |
| --- | --- |
| GitHub App name | Nome univoco, ad esempio `example-mia-monitor` |
| Homepage URL | https://github.com/egmdev2-coder/mia-factory |
| Callback URL | Vuoto |
| Request user authorization (OAuth) during installation | Disattivato |
| Enable Device Flow | Disattivato |
| Setup URL | Vuoto |
| Webhook → Active | Disattivato. MIA interroga GitHub periodicamente |
| Webhook URL, Webhook secret, Subscribe to events | Vuoti, nessun evento |
| Where can this GitHub App be installed? | **Only on this account** |

Non inserire l’URL privato della dashboard. Il controller non richiede un servizio web pubblico per il monitoraggio GitHub.

### Permessi

In **Permissions → Repository permissions** verifica queste quattro voci anche se hai aperto il link precompilato.

| Voce GitHub | Accesso | Funzione |
| --- | --- | --- |
| Actions | **Read-only** | Leggere lo stato delle esecuzioni CI |
| Issues | **Read-only** | Elencare le issue aperte |
| Metadata | **Read-only** | Identificare i repository. Se già selezionato, lascialo invariato |
| Pull requests | **Read-only** | Seguire le PR aperte |

- **Altri Repository permissions** — lascia tutto su **No access**, inclusi Administration, Artifact metadata, Checks, Contents, Deployments, Environments, Secrets, Variables e Workflows.
- **Organization permissions** e **Account permissions** — tutte le voci su **No access**.
- **Nessun Read and write**. MIA rifiuta l’installazione se GitHub restituisce privilegi aggiuntivi.

Premi **Create GitHub App**. Se stai modificando un’app, salva e verifica che le eventuali modifiche dei permessi siano state approvate anche sull’installazione.

## 4. Installazione

1. Nelle impostazioni dell’app scegli **Install App** dal menu laterale.
2. Premi **Install** accanto all’organizzazione corretta.
3. In **Repository access** scegli **All repositories**. Una selezione manuale viene rifiutata anche se comprende tutti i repository attuali.
4. Controlla il riepilogo. Devono comparire solo autorizzazioni di lettura. Conferma con **Install**.

Se l’app è già installata, apri **Configure** e verifica l’accesso. **Only on this account** limita chi può installare l’app. **All repositories** stabilisce quali repository dell’account saranno visibili.

## 5. Genera e trasferisci la chiave

Torna su **Settings → Developer settings → GitHub Apps → Edit**. Annota il **Client ID** dalla pagina dell’app. MIA ricava l’ID di installazione automaticamente. Non serve generare un client secret o un token personale.

Apri **Credentials → Key pairs → New key**. Se il pannello mostra **Private keys**, usa **Generate a private key**. GitHub scarica un file PEM. Trattalo come una password. Evita chat, cartelle sincronizzate, repository e log. Non mostrare il contenuto del file.

Se hai scaricato il PEM sulla workstation, trasferiscilo via SSH già verificato. Sostituisci i tre valori di esempio con il file esatto, l’host del controller e il percorso assoluto stampato da MIA. L’esempio si ferma se la destinazione esiste già.

```bash
KEY="$HOME/Downloads/example.private-key.pem"
HOST=user@controller
DEST=/Users/user/.config/mia-factory/github/example.pem
chmod 600 "$KEY" &&
ssh "$HOST" "test ! -e '$DEST' && test ! -L '$DEST'" &&
scp "$KEY" "$HOST:$DEST"
```

Sul controller, verifica che la directory e il PEM appartengano all’utente di MIA, senza link simbolici. Il risultato atteso è `700` per la directory e `600` per la chiave.

```bash
ORG=example
DIR="${MIA_HOME:-$HOME/.config/mia-factory}/github"
stat -f '%Su %Lp %N' "$DIR" "$DIR/$ORG.pem"
```

## 6. Collega l’app e verifica

**Prima di salvare**, verifica che i nomi dei repository, i titoli delle issue e i dati CI possano essere visibili sulla dashboard anche tramite il provider web configurato. Prova il rifiuto di un’identità diversa da quella autorizzata. Se sei in dubbio usa `mia access stop` e mantieni il monitor locale.

Sul controller esegui `mia org connect "$ORG"`. Inserisci il **Client ID** al prompt. Confronta il totale rilevato con l’inventario dell’organizzazione. Se coincide, digita **SALVA**. Invio annulla.

Se il servizio non è ancora attivo avvialo con `mia service monitor`. Attendi il ciclo successivo oppure forza una lettura con i comandi seguenti. Il reindirizzamento evita di stampare titoli privati.

```bash
mia sync >/dev/null
mia org status "$ORG"
```

| Campo | Esito atteso |
| --- | --- |
| `ts` | Timestamp Unix recente, maggiore di zero |
| `error` | `null` |
| `monitored` | Numero di repository in osservazione. Somma gli eventuali target espliciti della stessa organizzazione per ottenere il totale |
| `failures` | `0` |

Controlla sulla dashboard la sezione **GitHub App**. A ogni ciclo MIA aggiorna l’inventario. I repository nuovi compaiono e quelli rimossi o trasferiti escono dal monitoraggio. Nessuna di queste operazioni autorizza incarichi, retry, merge o release. I target espliciti configurati con `mia target` o `mia configure` hanno precedenza e continuano a usare gh con le proprie autorizzazioni.

## Diagnostica

| Sintomo | Verifica |
| --- | --- |
| `mia org` non riconosciuto | Controlla `mia --version` e `command -v mia` sul controller |
| Firma non riuscita o HTTP 401 | Controlla il Client ID, la chiave della stessa app, i permessi locali e l’ora del Mac |
| HTTP 403 o 404 | Controlla organizzazione, installazione attiva, permessi effettivi e limiti API |
| Selezione parziale o privilegi inattesi | Rivedi [permessi](#permessi) e [installazione](#4-installazione). Non aggiungere privilegi per tentativi |
| `Sync richiesta` | Attendi il ciclo o esegui `mia sync >/dev/null` |
| `failures` maggiore di zero | Controlla la dashboard o `mia status` in locale. Non condividere l’output integrale, che può contenere dati privati |
| Installazione cambiata | Ripeti `mia org connect "$ORG"` e confronta i totali |

Un errore di inventario nasconde i dati del ciclo precedente. Se una fonte fallisce, le altre restano visibili con un avviso. Il controller salta i nuovi invii automatici nel ciclo incompleto. Ogni ciclo richiede almeno due letture per repository oltre ad autenticazione, inventario e paginazione. Il polling predefinito riparte 180 secondi dopo la fine del ciclo. Per modulare la frequenza in primo piano usa `mia serve --interval 600` con il servizio fermo.

## Aggiornamento

Per aggiornare un controller 0.3.1 già in modalità monitor con ngrok, conserva prima un [backup privato](OPERATIONS.md). L’esempio usa il profilo `data-platform` e la revisione GitHub 0.3.2. Se il profilo esistente è `minimal`, modifica il parametro. La dashboard sarà temporaneamente irraggiungibile. AO resta attivo.

```bash
SRC="git+https://github.com/egmdev2-coder/mia-factory.git@efc94ff45f7c34cfd7744f5fe5a21ac7d55fb27a"
mia access stop &&
mia service stop &&
uvx --refresh --from "$SRC" mia setup mia --profile data-platform --cli-only --apply &&
mia service monitor &&
mia access start
```

Per il solo accesso locale esegui i tre comandi centrali rimuovendo `&&` dopo `mia service monitor`. Con proxy esterno disabilita prima l’inoltro e ripristinalo dopo la verifica locale. In caso di interruzione verifica `mia --version` e `mia service status`. Riparti dal passo fallito e mantieni chiuso l’accesso remoto fino al ripristino del monitor. Torna poi al passaggio 2.

## Revoca e ripristino

Per rimuovere l’organizzazione usa `mia org disconnect "$ORG"` e conferma con **SALVA**. I target espliciti restano attivi. Per revocare l’accesso effettivo disinstalla l’app e revoca la chiave su GitHub. Rimuovi le copie locali del PEM quando non servono più.

Il controller usa OpenSSL di sistema e un token di installazione temporaneo in memoria per ciclo. Il solo POST del modulo crea il token su api.github.com. Il modulo non passa la chiave ai processi AO. Chi può eseguire codice con l’utente del controller può comunque leggere il PEM. Isola i worker. Il backup portabile esclude il PEM ma contiene gli snapshot locali. Al ripristino gli snapshot sono azzerati. Ripristina la chiave separatamente o generane una nuova.

I test automatici usano dati sintetici e una firma locale. L’installazione reale e la verifica del totale richiedono l’accesso all’organizzazione.

## Documentazione GitHub

[Registrazione](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app) · [Modulo precompilato](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-using-url-parameters) · [Installazione](https://docs.github.com/en/apps/using-github-apps/installing-your-own-github-app) · [Chiavi private](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/managing-private-keys-for-github-apps) · [Token di installazione](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app)
