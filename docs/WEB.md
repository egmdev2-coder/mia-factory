# MIA su browser e telefono

Con il controller in osservazione puoi vedere coda, incarichi, PR e CI. Pausa e ripresa controllano i nuovi invii. La modalità automatica resta una scelta locale esplicita. Le sessioni attive si gestiscono da AO e i rilasci passano per GitHub.

## Scegli come accedere

MIA parte in locale. Non serve un account esterno per installare o usare la factory. Esegui `mia access providers` per vedere le opzioni e `mia access setup` per scegliere nel terminale. Le integrazioni sono alternative e sono caricate solo se selezionate.

| Provider | Uso | Autenticazione |
| --- | --- | --- |
| `local` | Solo loopback, scelta iniziale | Sessione e isolamento del Mac |
| `proxy` | Reverse proxy HTTPS già gestito, con dominio proprio | Gestita dal proxy, con identità verificata e chiave condivisa |
| `ngrok` | URL fornito dal servizio, connettore sul Mac | Google OAuth e indirizzo autorizzato |

Solo `mia access start` o la conferma esplicita di attivazione aprono l'ingresso remoto. Prima di cambiare provider esegui `mia access stop`. L'attivazione si applica al solo controller e non cambia i permessi di AO, GitHub o degli agenti. Se usi già la versione 0.3.1 puoi scegliere direttamente `mia access setup --provider NOME`. Se usi la 0.3.0 usa il comando di aggiornamento qui sotto sostituendo il nome del provider.

## Proxy HTTPS esterno

Per usare un reverse proxy esistente esegui `mia access setup --provider proxy` sul controller. Specifica solo il nome DNS in minuscolo, ad esempio `mia.example.org`, e una singola email consentita. Dopo `SALVA` MIA crea una chiave casuale in `$MIA_HOME/access/proxy.key`. Ogni nuova configurazione la sostituisce. Nessun software del proxy viene installato o modificato.

Configura il proxy sullo stesso Mac. Imposta HTTPS sulla porta 443 e richiedi autenticazione e autorizzazione su tutti i percorsi e metodi prima di inoltrare. Ricava l'indirizzo verificato dal provider di identità. Rifiuta il traffico anonimo o non autorizzato. Escludi cache e log delle credenziali.

Il proxy deve inoltrare verso `http://127.0.0.1:8765` e sovrascrivere gli header seguenti, ignorando quelli omonimi inviati dal browser.

| Header | Valore dal proxy |
| --- | --- |
| `Host` | Nome DNS pubblico esatto senza porta. Mai riscrivere su 127.0.0.1 |
| `X-Forwarded-Proto` | `https` |
| `X-Mia-User` | Email verificata dalla sessione autenticata in minuscolo |
| `X-Mia-Gateway` | Contenuto del file privato proxy.key, senza newline |

Conserva `Origin` e `X-MIA` della pagina. Non passare cookie e token del provider a MIA. Vietare il passaggio diretto a monte di header ricevuti dal client è essenziale. Se il proxy non può applicare queste regole, mantieni il profilo locale.

Dopo aver verificato il login sul proxy, esegui `mia access start`. Con una finestra privata controlla il blocco prima dell'autenticazione e con identità diversa, poi verifica lettura e pausa con l'identità ammessa. `mia access status` riporta lo stato locale, senza certificare la configurazione esterna. `mia access stop` revoca l'ingresso in MIA. Il proxy si arresta separatamente dal proprio gestore.

## ngrok · Prima attivazione da 0.3.0

Usa un Mac dedicato con FileVault e una sessione grafica attiva. Controlla che l'utente di MIA possa installare cask Homebrew e che il LaunchAgent della dashboard sia già in osservazione. Conserva una copia privata dello stato. Verifica che il trattamento delle informazioni dei repository da parte di ngrok sia autorizzato.

1. Accedi a [ngrok](https://dashboard.ngrok.com/). Identifica in [Domains](https://dashboard.ngrok.com/domains) il dominio assegnato, ad esempio `example.ngrok-free.dev`. Serve il dominio senza percorsi. Non creare endpoint manuali.
2. Scegli un solo indirizzo Google, con autenticazione a due fattori. Tieni disponibile [l'authtoken dell'agent](https://dashboard.ngrok.com/get-started/your-authtoken). Inseriscilo soltanto al prompt nascosto sull'M1. Evita screenshot, cronologia shell, chat e Git.
3. Sul controller esegui il comando seguente. Per replicare una revisione verificata aggiungi `@SHA` subito dopo `.git`.

```bash
uvx --refresh --from git+https://github.com/egmdev2-coder/mia-factory.git mia access onboard --provider ngrok
```

Il comando richiede un controller già installato, con la dashboard su 8765 e `auto=false`. Se manca il servizio MIA, avvia prima `mia service monitor` dopo aver verificato che nessun altro controller sia in esecuzione. Il comando si ferma se trova invio automatico attivo.

- `INSTALLA` installa il cask ngrok se manca, aggiorna la CLI persistente dalla revisione scelta, mantiene il profilo e riavvia MIA in osservazione. Non modifica AO.
- `SALVA` registra il dominio e l'indirizzo ammesso, poi chiede l'authtoken. Il token è in chiaro nel file locale privato `$MIA_HOME/access/agent.yml` con permessi 0600. Il backup portabile esclude la cartella access.
- `ATTIVA` carica il LaunchAgent `local.mia.ngrok`. La dashboard rimane vincolata a 127.0.0.1. MIA verifica un reindirizzamento al login prima di accettare richieste esterne. In caso di errore revoca l'accesso e tenta di fermare il connettore.

## Verifica reale

1. Controlla `mia access status`. Cerca `loaded`, `enabled` e `login_redirect` a true. Il controllo anonimo dimostra solo la presenza del reindirizzamento.
2. Da Safari privato, preferibilmente su rete cellulare, apri l'URL HTTPS. Sul piano gratuito può comparire un avviso ngrok. Prima del login non devono essere visibili dati. Un account Google diverso da quello autorizzato deve ricevere 403. Se vedi dati senza autorizzazione, esegui subito `mia access stop` e disattiva l'endpoint anche in ngrok.
3. Con l'account abilitato verifica lo stato. Nel pilota senza job prova pausa e ripresa. Su iPhone usa Condividi → Aggiungi alla schermata Home. Il collegamento Esci termina la sessione ngrok, mentre Google può mantenere la propria sessione nel browser.
4. Chiudi la connessione SSH e riprova dal telefono. Dopo un riavvio è necessario il login macOS. Se il Mac dorme o perde rete la dashboard diventa irraggiungibile.

## ngrok · Gestione successiva

| Comando | Effetto |
| --- | --- |
| `mia access setup --provider ngrok` | Configura dominio, email e authtoken senza attivare il connettore |
| `mia access start` | Attiva il servizio per la dashboard già aggiornata |
| `mia access status` | Verifica servizio e redirect anonimo |
| `mia access stop` | Revoca l'ingresso nella dashboard e rimuove il servizio ngrok dedicato. Conserva le impostazioni per un futuro avvio |

Per cambiare account, ferma il servizio, ripeti setup e start. Se sospetti una perdita, revoca l'authtoken dal portale ngrok. Per dismettere il Mac, dopo lo stop elimina anche la configurazione privata. Prima di fermare o aggiornare la dashboard disattiva sempre il suo connettore per evitare di inoltrare richieste a un'altra applicazione sulla stessa porta.

## Confini di sicurezza e costi

ngrok termina TLS e può vedere il traffico della dashboard. Il connettore usa Google OAuth, richiede corrispondenza esatta dell'indirizzo e aggiunge una prova casuale a ogni richiesta autorizzata. La dashboard controlla host e prova. Le azioni richiedono anche l'origine HTTPS e il token della pagina. L'ispezione locale ngrok è disabilitata. La porta 3001 di AO resta separata. Il loopback locale rimane accessibile ai processi dell'utente e della macchina. Non inoltrare direttamente la porta 8765 sul router.

L'aggiornamento automatico della pagina avviene ogni tre minuti da remoto, ogni 15 secondi in locale e si sospende nelle schede nascoste. Aggiorna rilegge l'ultimo stato del controller. Più schede e dispositivi consumano più richieste. Controlla [limiti del piano](https://ngrok.com/docs/pricing-limits/free-plan-limits) e [consumi](https://dashboard.ngrok.com/usage). Il servizio non acquista piani.

Riferimenti tecnici · [Google OAuth e restrizioni email](https://ngrok.com/docs/gateway/traffic-policy/actions/oauth) · [CLI](https://ngrok.com/docs/gateway/agent/cli) · [Configurazione v3](https://ngrok.com/docs/gateway/agent/config/v3).
