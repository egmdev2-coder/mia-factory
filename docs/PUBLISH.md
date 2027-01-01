# Pubblicare MIA Factory su PyPI

Questa procedura riguarda solo la distribuzione pubblica della CLI. Il controller MIA e i worker non hanno credenziali di pubblicazione. Le release dei progetti gestiti seguono i rispettivi workflow.

## 1 · Prepara l'account PyPI

[Registrati](https://pypi.org/account/register/) o accedi, verifica l'email, abilita la 2FA nelle [impostazioni](https://pypi.org/manage/account/) e conserva i codici di recupero in un luogo privato. Usa l'account che dovrà essere proprietario del pacchetto. Può avere un login diverso da GitHub.

## 2 · Proteggi l'environment GitHub

Per questo repository personale usa il proprietario GitHub `egmdev2-coder`. Puoi completare la procedura da solo.

1. Apri [Settings → Environments](https://github.com/egmdev2-coder/mia-factory/settings/environments). Scegli **New environment**, scrivi `pypi` e premi **Configure environment**. Se esiste già, aprilo.
2. In **Deployment protection rules** seleziona **Required reviewers**. Cerca `egmdev2-coder` e seleziona il profilo suggerito. Con un solo responsabile lascia **Prevent self-review** disattivato. In questo modo chi avvia il workflow può approvarlo in un secondo momento.
3. Lascia disattivato **Wait timer**. Se presente, deseleziona **Allow administrators to bypass configured protection rules**. Premi **Save protection rules**.
4. In **Deployment branches and tags** scegli **Selected branches and tags**. Premi **Add deployment branch or tag rule**, scegli il tipo **Branch**, inserisci `main` e premi **Add rule**. Deve esserci un'unica regola. Verifica che il tipo sia Branch.
5. Lascia vuoti **Environment secrets** e **Environment variables**. Riapri l'environment e verifica nome, reviewer e regola salvati.

Un collaboratore con permesso di scrittura può contribuire al codice. La configurazione dell'environment di un repository personale spetta al proprietario. Proteggi anche il branch e revisiona le modifiche a workflow, pacchetto e script prima di approvare una pubblicazione.

## 3 · Registra il Trusted Publisher

Per il primo rilascio apri [PyPI → Publishing](https://pypi.org/manage/account/publishing/), scegli GitHub nella sezione per aggiungere un **pending publisher** e compila esattamente questi valori.

| Campo | Valore |
| --- | --- |
| PyPI Project Name | `mia-jeeg` |
| Owner | `egmdev2-coder` |
| Repository name | `mia-factory` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

Conferma con **Add**. Il nome del pacchetto Python è `mia-jeeg`. Il repository GitHub mantiene il nome `mia-factory`. Il campo workflow usa il solo nome file. Il publisher in attesa non riserva il nome. Controlla se [il progetto](https://pypi.org/project/mia-jeeg/) esiste già. Se appartiene ad altri fermati e scegli un nuovo nome aggiornando metadati, installer, test e documentazione. Se è già tuo, gestisci il publisher dalle impostazioni del progetto esistente.

## 4 · Verifica senza pubblicare

1. Attendi che [Factory checks](https://github.com/egmdev2-coder/mia-factory/actions/workflows/checks.yml) sia verde su `main`.
2. Apri [Actions → Package release](https://github.com/egmdev2-coder/mia-factory/actions/workflows/release.yml) e premi **Run workflow**. Scegli branch `main`, destinazione `verify` e versione `0.3.2` senza prefisso. Usa sempre il numero effettivo in pyproject.toml.
3. Verifica che **build** e **guard** siano verdi e **publish** sia saltato. Il primo esegue test, build, controllo archivi, installazione da indice locale e `twine check --strict`. Rende disponibili i digest SHA-256 e l'artefatto `python-dist` per sette giorni. Il secondo controlla commit, CI, presenza di reviewer e regola su main. Verifica a mano anche il login del reviewer e le opzioni del punto 2. La modalità verify non prova l'autenticazione a PyPI.
4. Se guard fallisce, apri lo step rosso. Controlla che il commit sia ancora in testa a main, che la CI di push sia conclusa con successo e che l'environment abbia le protezioni previste.

Le PR che modificano il pacchetto eseguono la build. Per i branch interni guard segnala nel riepilogo eventuali protezioni mancanti su pypi, in sola lettura. Ogni avvio manuale le richiede e si ferma se mancano. Il job publish è escluso dalle PR. Push e merge ordinari non inviano file a PyPI.

## 5 · Pubblica con approvazione umana

Solo quando vuoi rendere pubblici i file, avvia nuovamente **Package release** su `main` con `pypi` e la stessa versione. Il workflow ricostruisce i file. Prima di approvare, controlla il commit, i risultati e i digest di questa esecuzione. Se main è cambiato ripeti la verifica.

Apri il run in attesa. Seleziona **Review deployments → pypi → Approve and deploy**. In caso di dubbi scegli **Reject**. Il job autorizzato scarica gli artefatti dallo stesso run e usa l'identità OIDC di GitHub Actions. Non inserire password o token PyPI in GitHub.

Dopo il successo verifica [versione, provenienza e hash su PyPI](https://pypi.org/project/mia-jeeg/0.3.2/) e prova da una cartella vuota.

```bash
uvx --refresh mia-jeeg@0.3.2 --version
uvx mia-jeeg@0.3.2 setup mia
uvx mia-jeeg@0.3.2 setup
```

Il secondo comando è un'anteprima. Il terzo apre la configurazione interattiva. Per una nuova versione aggiorna il numero e il changelog via PR. Se una pubblicazione è difettosa, valuta lo yank su PyPI e prepara una nuova versione. I nomi file già pubblicati non sono riutilizzabili.

## Prova facoltativa con TestPyPI

Usa un [account TestPyPI](https://test.pypi.org/manage/account/publishing/) e un environment GitHub separato `testpypi`. Ripeti le regole del punto 2 e la configurazione del punto 3 con lo stesso nome di progetto e workflow e con environment `testpypi`. Scegli la destinazione `testpypi` in Actions. Questa operazione pubblica file accessibili pubblicamente sull'indice di prova. Per provare l'indice usa `UV_DEFAULT_INDEX=https://test.pypi.org/simple/ uvx --isolated mia-jeeg@0.3.2 --version`.

## Riferimenti

[GitHub Environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) · [Creazione del progetto su PyPI](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) · [Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/)
