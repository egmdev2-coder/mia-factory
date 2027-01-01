"""Opt-in ngrok gateway for the dashboard only. Credentials stay off argv and Git."""
import getpass
import warnings
import http.client
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

from . import config as cfg, health

LABEL = "local.mia.ngrok"
HEADER = "X-Mia-Gateway"
DOMAIN = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.ngrok-free\.(?:dev|app)")
EMAIL = re.compile(r"[a-z0-9._+-]+@[a-z0-9.-]+\.[a-z]{2,}")


def folder():
    return cfg.HOME / "access"


def policy(email, proof):
    cfg.require(EMAIL.fullmatch(email), "Indirizzo Google non valido")
    identity = "actions.ngrok.oauth.identity.email"
    return {"on_http_request": [
        {"actions": [{"type": "oauth", "config": {"provider": "google"}}]},
        {"expressions": [f"{identity} != '{email}'"],
         "actions": [{"type": "deny", "config": {"status_code": 403}}]},
        {"expressions": [f"{identity} == '{email}'"], "actions": [
            {"type": "remove-headers", "config": {"headers": [HEADER.lower()]}},
            {"type": "add-headers", "config": {"headers": {HEADER.lower(): proof}}},
        ]},
    ]}


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    os.replace(tmp.name, path)


def gateway():
    """Only an enabled, private gateway may admit requests from outside loopback."""
    try:
        path = folder() / "enabled.json"
        if path.stat().st_mode & 0o077:
            return None
        doc = json.loads(path.read_text())
        if DOMAIN.fullmatch(doc["host"]) and re.fullmatch(r"[a-f0-9]{64}", doc["proof"]):
            return doc
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return None


def origin(headers, port):
    host = headers.get("Host", "")
    if len(headers.get_all("Host", [])) != 1:
        return None
    if host == f"127.0.0.1:{port}":
        if any(h in headers for h in (HEADER, "Forwarded", "X-Forwarded-For", "X-Forwarded-Host",
                                      "X-Forwarded-Proto")):
            return None
        return "http://" + host
    gate = gateway()
    proofs = headers.get_all(HEADER, [])
    if (gate and host == gate["host"] and len(proofs) == 1 and proofs[0].isascii()
            and secrets.compare_digest(proofs[0], gate["proof"])):
        return "https://" + host
    return None


def configure():
    from .console import ask, banner, prompt_ready
    prompt_ready()
    banner("WEB ACCESS / GOOGLE")
    print("  Solo dashboard. Il traffico HTTPS termina presso ngrok.")
    print("  Usa il dominio assegnato in https://dashboard.ngrok.com/domains")
    host = ask("Dominio ngrok-free.dev o ngrok-free.app", valid=lambda x:
               DOMAIN.fullmatch(x.lower().removeprefix("https://").rstrip("/")))
    host = host.lower().removeprefix("https://").rstrip("/")
    email = ask("Unico indirizzo Google ammesso", valid=lambda x: EMAIL.fullmatch(x.lower())).lower()
    print("  https://" + host + "  ·  " + email)
    print("  Authtoken salvato in un file privato 0600. Nessuna apertura fino a mia access start.")
    if ask("Digita SALVA per proseguire", "annulla") != "SALVA":
        return "Annullato"
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            token = getpass.getpass("  Authtoken ngrok (nascosto) › ").strip()
        except getpass.GetPassWarning:
            raise ValueError("Usa un terminale che supporti input nascosto.") from None
    cfg.require(re.fullmatch(r"[a-zA-Z0-9_.-]{15,256}", token), "Authtoken non valido")
    root = folder()
    root.mkdir(mode=0o700, exist_ok=True)
    cfg.require(not root.is_symlink() and not root.stat().st_mode & 0o077, "Controlla i permessi di access/")
    agent = {"version": "3", "agent": {"authtoken": token, "web_addr": False}}
    write(root / "agent.yml", json.dumps(agent).encode())
    write(root / "settings.json", json.dumps(dict(host=host, email=email)).encode())
    return "Configurazione locale salvata. Avvia con mia access start."


def probe(host):
    """No credentials, no redirects. A login challenge is necessary but not sufficient."""
    con = http.client.HTTPSConnection(host, timeout=6)
    try:
        con.request("GET", "/state", headers={"ngrok-skip-browser-warning": "1"})
        response = con.getresponse()
        dest = urlsplit(response.getheader("Location", ""))
        return (response.status in (301, 302, 303, 307, 308) and dest.scheme == "https"
                and dest.hostname in ("idp.ngrok.com", "accounts.google.com"))
    except (OSError, ValueError, http.client.HTTPException):
        return False
    finally:
        con.close()


def onboard():
    """Upgrade an existing monitor from a pinned uvx source. Never switch an auto controller."""
    from . import bootstrap
    from .console import ask, banner, prompt_ready
    prompt_ready()
    banner("MIA / WEB + MOBILE")
    config = cfg.read()
    cfg.require(health.gui(), "Accedi alla sessione grafica di macOS.")
    cfg.require(health.dashboard_mode() == "monitor",
                "Richiesto il controller in osservazione sulla porta 8765. Verifica mia service status.")
    cfg.require(health.capture("/bin/launchctl", "print", f"gui/{os.getuid()}/local.mia.factory") is not None,
                "Serve il servizio MIA gestito da launchd.")
    plan = bootstrap.setup("mia", config["profile"], cli_only=True)
    missing = not shutil.which("ngrok")
    if missing:
        cfg.require(health.brew_access(), "Controlla i permessi di Homebrew.")
        print("  Installa il cask ngrok tramite Homebrew.")
    print("  Aggiorna la CLI da", plan["source"])
    print("  Riavvia solo MIA in osservazione. Il servizio AO rimane invariato.")
    if ask("Digita INSTALLA per preparare il Mac", "annulla") != "INSTALLA":
        return "Annullato"
    if missing:
        subprocess.run(["brew", "install", "--cask", "ngrok"], check=True)
    result = bootstrap.setup("mia", config["profile"], apply=True, cli_only=True)
    cli = result["bin"]
    cfg.require(health.dashboard_mode() == "monitor", "Modalità cambiata. Verifica il controller.")
    subprocess.run([cli, "service", "monitor"], check=True)
    saved = configure()
    if saved == "Annullato":
        return "Mac aggiornato. Accesso remoto non configurato."
    if ask("Digita ATTIVA per avviare ngrok con login Google", "annulla") != "ATTIVA":
        return saved
    return access("start")


def access(action):
    cfg.require(platform.system() == "Darwin" and os.getuid() != 0, "Serve macOS senza sudo")
    domain = f"gui/{os.getuid()}"
    job = domain + "/" + LABEL
    plist = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
    root = folder()
    enabled = root / "enabled.json"
    loaded = health.capture("/bin/launchctl", "print", job) is not None
    if action == "stop":
        enabled.unlink(missing_ok=True)
        if loaded:
            subprocess.run(["/bin/launchctl", "bootout", job], check=True)
        plist.unlink(missing_ok=True)
        (root / "policy.json").unlink(missing_ok=True)
        return "Ingresso remoto disabilitato. La configurazione privata è conservata."
    cfg.require(cfg.read()["node"] == "mia", "Attiva l'accesso web sul controller MIA.")
    if action == "status":
        gate = gateway()
        return dict(loaded=loaded, enabled=bool(gate), url="https://" + gate["host"] if gate else None,
                    login_redirect=bool(gate and loaded and probe(gate["host"])))
    cfg.require(not loaded and not enabled.exists() and not plist.exists(),
                "Configurazione attiva. Controlla mia access status, poi mia access stop prima di modificarla.")
    if action == "onboard":
        return onboard()
    if action == "setup":
        return configure()
    cfg.require(action == "start" and health.gui(), "Accedi al desktop macOS di questo utente.")
    exe = shutil.which("ngrok")
    cfg.require(exe, "Installa ngrok con brew install --cask ngrok.")
    cfg.require(health.dashboard_mode(require_access=True) in ("monitor", "auto"),
                "Avvia la dashboard aggiornata con mia service monitor.")
    agent = root / "agent.yml"
    cfg.require(agent.is_file() and not agent.stat().st_mode & 0o077, "Esegui mia access setup.")
    settings = json.loads((root / "settings.json").read_text())
    host = settings["host"]
    cfg.require(DOMAIN.fullmatch(host), "Dominio non valido.")
    proof = secrets.token_hex(32)
    policy_file = root / "policy.json"
    write(policy_file, json.dumps(policy(settings["email"], proof)).encode())
    cfg.require(health.capture(exe, "config", "check", "--config", str(agent)) is not None,
                "Configurazione ngrok non valida. Controlla la versione e ripeti mia access setup.")
    args = [exe, "http", health.DASHBOARD, "--url", "https://" + host, "--config", str(agent),
            "--traffic-policy-file", str(policy_file), "--inspect=false"]
    plist.parent.mkdir(parents=True, exist_ok=True)
    write(plist, plistlib.dumps(dict(Label=LABEL, ProgramArguments=args, RunAtLoad=True,
                                    KeepAlive=True, ThrottleInterval=30)))
    try:
        subprocess.run(["/bin/launchctl", "bootstrap", domain, str(plist)], check=True)
        for _ in range(5):
            time.sleep(2)
            if probe(host):
                write(enabled, json.dumps(dict(host=host, proof=proof)).encode())
                return "Login Google richiesto. Verifica in una finestra privata https://" + host
        raise RuntimeError("Login ngrok non confermato. Verifica dominio, authtoken, piano e connessione.")
    except BaseException:
        enabled.unlink(missing_ok=True)
        health.capture("/bin/launchctl", "bootout", job)
        plist.unlink(missing_ok=True)
        raise
