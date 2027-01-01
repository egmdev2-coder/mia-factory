# MIA su browser e telefono

Con il controller in osservazione puoi vedere coda, incarichi, PR e CI. Pausa e ripresa controllano i nuovi invii. La modalità automatica resta una scelta locale esplicita. Le sessioni attive si gestiscono da AO e i rilasci passano per GitHub.

## Prima attivazione da 0.3.0

Usa un Mac dedicato con FileVault e una sessione grafica attiva. Controlla che l'utente di MIA possa installare cask Homebrew e che il LaunchAgent della dashboard sia già in osservazione. Conserva una copia privata dello stato. Verifica che il trattamento delle informazioni dei repository da parte di ngrok sia autorizzato.

1. Accedi a [ngrok](https://dashboard.ngrok.com/). Identifica in [Domains](https://dashboard.ngrok.com/domains) il dominio assegnato, ad esempio `example.ngrok-free.dev`. Serve il dominio senza percorsi. Non creare endpoint manuali.
2. Scegli un solo indirizzo Google, con autenticazione a due fattori. Tieni disponibile [l'authtoken dell'agent](https://dashboard.ngrok.com/get-started/your-authtoken). Inseriscilo soltanto al prompt nascosto sull'M1. Evita screenshot, cronologia shell, chat e Git.
3. Sul controller esegui il comando seguente. Per replicare una revisione verificata aggiungi `@SHA` subito dopo `.git`.

```bash
uvx --refresh --from git+https://github.com/egmdev2-coder/mia-factory.git mia access onboard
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

## Gestione successiva

| Comando | Effetto |
| --- | --- |
| `mia access setup` | Configura dominio, email e authtoken senza attivare il connettore |
| `mia access start` | Attiva il servizio per la dashboard già aggiornata |
| `mia access status` | Verifica servizio e redirect anonimo |
| `mia access stop` | Revoca l'ingresso nella dashboard e rimuove il servizio ngrok dedicato. Conserva le impostazioni per un futuro avvio |

Per cambiare account, ferma il servizio, ripeti setup e start. Se sospetti una perdita, revoca l'authtoken dal portale ngrok. Per dismettere il Mac, dopo lo stop elimina anche la configurazione privata. Prima di fermare o aggiornare la dashboard disattiva sempre il suo connettore per evitare di inoltrare richieste a un'altra applicazione sulla stessa porta.

## Confini di sicurezza e costi

ngrok termina TLS e può vedere il traffico della dashboard. Il connettore usa Google OAuth, richiede corrispondenza esatta dell'indirizzo e aggiunge una prova casuale a ogni richiesta autorizzata. La dashboard controlla host e prova. Le azioni richiedono anche l'origine HTTPS e il token della pagina. L'ispezione locale ngrok è disabilitata. La porta 3001 di AO resta separata. Il loopback locale rimane accessibile ai processi dell'utente e della macchina. Non inoltrare direttamente la porta 8765 sul router.

L'aggiornamento automatico della pagina avviene ogni tre minuti da remoto, ogni 15 secondi in locale e si sospende nelle schede nascoste. Aggiorna rilegge l'ultimo stato del controller. Più schede e dispositivi consumano più richieste. Controlla [limiti del piano](https://ngrok.com/docs/pricing-limits/free-plan-limits) e [consumi](https://dashboard.ngrok.com/usage). Il servizio non acquista piani.

Riferimenti tecnici · [Google OAuth e restrizioni email](https://ngrok.com/docs/gateway/traffic-policy/actions/oauth) · [CLI](https://ngrok.com/docs/gateway/agent/cli) · [Configurazione v3](https://ngrok.com/docs/gateway/agent/config/v3).
