# Profili, agenti e MCP

Il catalogo [catalog.json](../mia/catalog.json) contiene i ruoli logici e le skill. Ogni ruolo specifica nell'ordine nodo, harness AO e identificatori delle skill. Le skill sono istruzioni versionate incluse nel prompt di ciascun incarico. Il controller non installa plugin globali né assegna permessi in base al prompt.

## Profilo data-platform

È il profilo iniziale per un prodotto multi-repository con dati, API, raccolta documenti e frontend. Abilitare un ruolo lo rende selezionabile. Non consuma token finché non viene lanciato.

| Attività | Ruolo | Nodo | Runtime iniziale |
| --- | --- | --- | --- |
| Ordine delle attività e analisi di impatto | lead, architect | MIA | Claude Code |
| Servizi e pipeline | backend, data | MIA | Codex |
| Lettura fonti e strategie di acquisizione su fixture | crawler | JEEG | Codex |
| Interfaccia e test di accettazione | frontend, qa | JEEG | Antigravity |
| Migrazioni proposte e controllo RLS | database | JEEG | Claude Code |
| Validazione indipendente del dato | data-qa | MIA | Antigravity |
| Revisione, sicurezza, evidenze di rilascio | review, security, release-audit | MIA | Claude Code |
| Analisi CI e documentazione | ci, docs | MIA | Codex |

I ruoli opzionali sono product, analyst, mobile, ux, ml, accessibility, platform, sre, performance e support. Per attivarne uno aggiungilo a `roles` e ai ruoli dei soli target pertinenti nel file locale. Il profilo minimal include lead, backend, review, qa e docs. Sceglilo all'inizializzazione con `mia init mia --profile minimal` e analogamente su JEEG.

Un ruolo usa sempre il runtime indicato nel catalogo. Con `models` scegli identificativi dei modelli realmente disponibili per quel runtime e piano, verificati con un test manuale sul nodo. Se non specifichi un modello vale la configurazione AO. Non è previsto un passaggio automatico alle API a pagamento.

Il seguente frammento di configurazione privata aggiunge un secondo worker. Usa un nome diverso per ogni macchina. Associala ad AO col nome maiuscolo corrispondente e registra i suoi cloni con `mia bind`. Per ulteriori worker inizializza il software in modalità jeeg. Le route e i limiti risiedono solo su MIA.

```json
{
  "nodes": {"mia": 1, "jeeg": 1, "jeeg2": 1},
  "routes": {"frontend": "jeeg2"},
  "models": {}
}
```

Per una nuova specializzazione aggiungi la skill con input, procedura e prove richieste, componi il ruolo, esegui i test e reinstalla la CLI. I profili esistenti non vengono sovrascritti dagli aggiornamenti. I ruoli sono sessioni worker AO, inclusi quelli di analisi. Il coordinatore logico non può decidere autonomamente quali nuove issue abilitare.

## MCP per progetto

Il [registro iniziale](../mia/mcp.json) viene copiato in `config.json` sul nodo. Tutti gli endpoint sono inattivi finché l'operatore non esporta e applica un frammento nel client appropriato. Nessun token deve comparire in quel file, nell'URL o nel repository. Usa il login del provider o il portachiavi supportato dal client.

| Server | Vincolo iniziale | Uso |
| --- | --- | --- |
| [Cloud Monitoring](https://docs.cloud.google.com/monitoring/docs/use-monitoring-mcp) | Abilita l'API e assegna lettura solo sul progetto di test. Servono credenziali Google e header secondo il client. | Metriche e diagnostica. Nessun accesso al deploy. |
| [Supabase](https://supabase.com/docs/guides/ai-tools/mcp) | Sostituisci REPLACE_ME con la reference del progetto di sviluppo. Limita feature e SQL in sola lettura. | Analisi schema e documentazione. |
| [Crawl4AI](https://docs.crawl4ai.com/core/self-hosting/) | L'esempio SSE si riferisce al server self-hosted locale e richiede un client compatibile. | Per il cloud configura l'endpoint MCP effettivo del tuo piano solo dopo verifica dei costi. |

```bash
mia mcp ci gcp-monitoring
mia mcp backend supabase --client codex
mia mcp crawler crawl4ai --client claude
```

Per Claude Code l'output è un frammento JSON mcpServers. Per Codex è TOML e supporta unicamente gli endpoint HTTP del registro. Integra il frammento in una configurazione privata dedicata al progetto conservando le altre voci. Verifica le autorizzazioni e fai una prova di sola lettura prima di consentirne l'uso. Per agy configura gli stessi endpoint dall'interfaccia MCP della versione installata, verificando i trasporti disponibili. L'esportatore non configura agy automaticamente.

Per aggiungere server futuri, inserisci in `mcp` una voce con nome, type http o sse, url HTTPS oppure loopback e lista roles. Esempio per un endpoint interno di documentazione:

```json
{"handbook": {"type":"http","url":"https://docs.example.org/mcp","roles":["docs","lead"]}}
```

Esegui `mia mcp docs handbook`. La verifica del ruolo protegge l'esportazione. Il controllo reale degli accessi spetta a identità, server e client. Evita MCP globali con permessi condivisi tra tutti i worker.
