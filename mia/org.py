"""Read-only, organization-wide inventory via a GitHub App. No fallback to user credentials."""
import base64
import http.client
import json
import os
import re
import stat
import subprocess
import time
from urllib.parse import urlencode

from . import config as cfg, github
from .tracing import emit, span

READ = {"actions": "read", "issues": "read", "pull_requests": "read"}
ERRORS = (ValueError, KeyError, TypeError, RuntimeError, OSError, subprocess.TimeoutExpired,
          http.client.HTTPException)


def owner(name):
    cfg.require(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,38}", name), "Nome organizzazione non valido")
    return name


def registration(name):
    url = f"https://github.com/organizations/{owner(name)}/settings/apps/new?"
    return url + urlencode(dict(name=name[:22] + "-mia-monitor", public="false",
                                url="https://github.com/egmdev2-coder/mia-factory",
                                webhook_active="false", request_oauth_on_install="false", **READ))


def key_path(name):
    return cfg.HOME / "github" / (owner(name) + ".pem")


def jwt(name, client):
    key = key_path(name)
    for path, kind in [(key.parent, stat.S_ISDIR), (key, stat.S_ISREG)]:
        meta = path.lstat()
        cfg.require(kind(meta.st_mode) and not meta.st_mode & 0o077 and meta.st_uid == os.getuid(),
                    "Verifica proprietario, cartella github 0700 e chiave 0600 senza link simbolici.")
    cfg.require(re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", client), "Client ID non valido")

    def enc(data):
        return base64.urlsafe_b64encode(data).rstrip(b"=")
    now = int(time.time())
    payload = json.dumps(dict(iat=now - 60, exp=now + 480, iss=client)).encode()
    message = enc(b'{"alg":"RS256","typ":"JWT"}') + b"." + enc(payload)
    signed = subprocess.run(["/usr/bin/openssl", "dgst", "-sha256", "-sign", str(key),
                             "-passin", "pass:"], input=message, capture_output=True, timeout=10)
    cfg.require(signed.returncode == 0 and signed.stdout, "Firma non riuscita. Verifica la chiave PEM.")
    return (message + b"." + enc(signed.stdout)).decode("ascii")


def request(token, path, body=None):
    # Fixed host. Never follow redirects with credentials or print server responses.
    conn = http.client.HTTPSConnection("api.github.com", timeout=30)
    headers = {"User-Agent": "mia-factory-monitor", "Accept": "application/vnd.github+json",
               "Authorization": "Bearer " + token, "Content-Type": "application/json"}
    try:
        conn.request("GET" if body is None else "POST", "/" + path,
                     None if body is None else json.dumps(body), headers)
        res = conn.getresponse()
        if res.status not in (200, 201):
            raise RuntimeError(f"GitHub App HTTP {res.status}. Verifica installazione, permessi e quota.")
        return json.loads(res.read())
    finally:
        conn.close()


def login(name, client, expected=None):
    signed = jwt(name, client)
    install = request(signed, f"orgs/{name}/installation")
    ident = int(install["id"])
    cfg.require(expected is None or expected == ident, "Installazione cambiata. Ripeti mia org connect.")
    cfg.require(install["account"]["login"].lower() == name and install["account"]["type"] == "Organization"
                and install["repository_selection"] == "all" and not install.get("suspended_at"),
                "Serve una installazione attiva su tutti i repository dell’organizzazione.")
    permissions = install["permissions"]
    cfg.require(READ.items() <= permissions.items() and
                permissions.items() <= {**READ, "metadata": "read"}.items(),
                "Consenti solo Actions, Issues, Pull requests e Metadata in lettura.")
    result = request(signed, f"app/installations/{ident}/access_tokens", {"permissions": READ})
    cfg.require(result["token"] and result["permissions"].items() <= {**READ, "metadata": "read"}.items(),
                "Permessi inattesi per il token di installazione")
    return ident, result["token"]


def inventory(name, token):
    repos = {}
    total = None
    page = 1
    while True:
        batch = request(token, f"installation/repositories?per_page=100&page={page}")
        if total is None:
            total = int(batch["total_count"])
        cfg.require(total == batch["total_count"], "Inventario cambiato durante la scansione. Riprova.")
        for item in batch["repositories"]:
            repo = item["full_name"].lower()
            cfg.repo_id(repo)
            cfg.require(repo.startswith(name + "/") and repo not in repos, "Inventario incoerente")
            repos[repo] = {"archived": bool(item["archived"]), "fork": bool(item["fork"])}
        if len(repos) == total:
            return dict(sorted(repos.items()))
        cfg.require(batch["repositories"] and len(repos) < total, "Inventario incompleto")
        page += 1


def scan(repo, token):
    def fetch(path, pages):
        cfg.require(path.startswith("repos/" + repo + "/"), "Percorso fuori repository")
        if not pages:
            return request(token, path)
        rows = []
        while True:
            batch = request(token, path + "&page=" + str(len(rows) // 100 + 1))
            rows.extend(batch)
            if len(batch) < 100:
                return rows
    missing = []
    def read(path, pages=False):
        try:
            return fetch(path, pages)
        except ERRORS as exc:
            part = "Issue e PR" if pages else "Actions"
            missing.append(part + " · " + (str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__))
            return [] if pages else {"workflow_runs": []}

    result = github.scan(repo, None, read)
    if missing:
        result["error"] = " / ".join(missing)
    return result


def sync(db, c):
    failures = []
    for name, spec in c.get("organizations", {}).items():
        rows = {}
        error = None
        try:
            with span("org.inventory"):
                _, token = login(name, spec["client"], spec["installation"])
                repos = inventory(name, token)
                emit("org.repositories", count=len(repos))
            for repo, flags in repos.items():
                if repo in c["targets"]:
                    continue
                row = rows[repo] = dict(**flags, monitor=True, error=None, ts=int(time.time()))
                try:
                    with span("org.scan", target=cfg.repo_id(repo)):
                        row.update(scan(repo, token))
                except ERRORS as exc:
                    row["error"] = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
                if row["error"]:
                    failures.append(repo)
                    emit("org.incomplete", "error", target=cfg.repo_id(repo))
        except ERRORS as exc:
            rows = {}
            error = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
            failures.append(name)
            emit("org.inventory.failed", "error", error=type(exc).__name__)
        with db:
            db.execute("INSERT OR REPLACE INTO inventory VALUES(?,?,?,?,?)",
                       (name, spec["installation"], int(time.time()), json.dumps(rows), error))
    return failures


def report(db, c):
    orgs, repos = {}, {}
    for name, spec in c.get("organizations", {}).items():
        row = db.execute("SELECT ts,data,error FROM inventory WHERE org=? AND installation=?",
                         (name, spec["installation"])).fetchone()
        items = json.loads(row["data"]) if row else {}
        repos.update({k:v for k,v in items.items() if k not in c["targets"]})
        orgs[name] = dict(ts=row["ts"] if row else 0, error=row["error"] if row else "Sync richiesta",
                          monitored=sum(k not in c["targets"] for k in items),
                          failures=sum(bool(v.get("error")) for v in items.values()))
    return orgs, repos


def manage(db, c, action, name):
    from .console import ask, banner, prompt_ready
    name = owner(name.lower())
    if action == "setup":
        directory = key_path(name).parent
        directory.mkdir(mode=0o700, exist_ok=True)
        cfg.require(not directory.is_symlink() and directory.stat().st_uid == os.getuid()
                    and not directory.stat().st_mode & 0o077, "Verifica cartella github 0700")
        return f"{registration(name)}\nChiave privata sul controller (0600) · {key_path(name)}"
    orgs = c.get("organizations", {})
    if action == "status":
        cfg.require(name in orgs, "Organizzazione non collegata")
        return report(db, c)[0][name]
    prompt_ready()
    banner("GITHUB APP / " + name)
    path = cfg.HOME / "config.json"
    initial = path.read_bytes()
    cfg.require(json.loads(initial) == c,
                "Configurazione aggiornata. Riprova.")
    if action == "connect":
        print("  Chiave privata locale ·", key_path(name))
        client = ask("Client ID della GitHub App")
        ident, token = login(name, client)
        repos = inventory(name, token)
        print(f"  {len(repos)} repository · {sum(x['archived'] for x in repos.values())} archiviati")
        print("  Solo osservazione. I target espliciti mantengono le proprie regole.")
        print("  Titoli di issue, PR e CI saranno visibili anche sulla dashboard remota se abilitata.")
        orgs[name] = dict(client=client, installation=ident)
    else:
        cfg.require(action == "disconnect" and name in orgs, "Organizzazione non collegata")
        print("  Rimuove il monitoraggio locale. Revoca separatamente app e chiave su GitHub.")
        del orgs[name]
    if ask("Digita SALVA per confermare", "annulla") != "SALVA":
        return "Annullato"
    cfg.require(path.read_bytes() == initial, "Configurazione aggiornata. Riprova.")
    c["organizations"] = orgs
    cfg.put(path, c)
    with db:
        db.execute("DELETE FROM inventory WHERE org=?", (name,))
    return "Collegata. Verifica al prossimo ciclo con mia org status " + name if action == "connect" else "Scollegata"
