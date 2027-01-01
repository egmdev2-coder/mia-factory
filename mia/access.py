"""Dashboard ingress. Local by default, one explicit remote provider at a time."""
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile

from . import config as cfg, health

PROVIDERS = {"local": "solo questo Mac", "proxy": "proxy HTTPS autenticato già gestito",
             "ngrok": "dominio ngrok e login Google"}
DNS = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
HEADER = "X-Mia-Gateway"
EMAIL = re.compile(r"[a-z0-9._+-]+@[a-z0-9.-]+\.[a-z]{2,}")


def folder():
    return cfg.HOME / "access"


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
        if (doc["provider"] in ("ngrok", "proxy") and DNS.fullmatch(doc["host"])
                and re.fullmatch(r"[a-f0-9]{64}", doc["proof"])
                and (doc["provider"] != "proxy" or EMAIL.fullmatch(doc["email"]))):
            return doc
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return None


def origin(headers, port):
    host = headers.get("Host", "")
    if len(headers.get_all("Host", [])) != 1:
        return None
    if host == f"127.0.0.1:{port}":
        if any(h in headers for h in (HEADER, "X-Mia-User", "Forwarded", "X-Forwarded-For", "X-Forwarded-Host",
                                      "X-Forwarded-Proto")):
            return None
        return "http://" + host
    gate = gateway()
    if gate and gate["provider"] == "proxy":
        if (headers.get_all("X-Mia-User", []) != [gate["email"]]
                or headers.get_all("X-Forwarded-Proto", []) != ["https"]):
            return None
    proofs = headers.get_all(HEADER, [])
    if (gate and host == gate["host"] and len(proofs) == 1 and proofs[0].isascii()
            and secrets.compare_digest(proofs[0], gate["proof"])):
        return "https://" + host
    return None


def onboard(provider):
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
    missing = provider == "ngrok" and not shutil.which("ngrok")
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
    saved = access("setup", provider)
    if provider == "proxy":
        return saved
    if saved == "Annullato":
        return "Mac aggiornato. Accesso remoto non configurato."
    if ask("Digita ATTIVA per avviare ngrok con login Google", "annulla") != "ATTIVA":
        return saved
    return access("start")


def access(action, provider=None):
    if action == "providers":
        return PROVIDERS
    root = folder()
    settings = root / "settings.json"
    if action in ("setup", "onboard"):
        from .console import menu, prompt_ready
        prompt_ready()
        cfg.require(not (root / "enabled.json").exists(), "Prima disabilita con mia access stop.")
        provider = provider or menu("Accesso dashboard", PROVIDERS, "local")
        if provider == "local":
            if settings.exists():
                from .console import ask
                if ask("Digita LOCALE per deselezionare il provider configurato", "annulla") != "LOCALE":
                    return "Annullato"
                settings.unlink()
            return "Dashboard locale. Nessun servizio esterno attivato."
        cfg.require(cfg.read()["node"] == "mia", "Configura il controller MIA.")
        if action == "onboard":
            return onboard(provider)
    else:
        cfg.require(provider is None, "Scegli il provider con setup oppure onboard.")
        gate = gateway()
        if action == "stop":
            (root / "enabled.json").unlink(missing_ok=True)
        provider = (gate["provider"] if gate else
                    json.loads(settings.read_text())["provider"] if settings.exists() else "local")
        if provider == "local":
            cfg.require(action in ("status", "stop"), "Scegli prima un provider con mia access setup.")
            return dict(provider="local", enabled=False)
        if action != "stop":
            cfg.require(cfg.read()["node"] == "mia", "Serve il controller MIA.")
    if provider == "ngrok":
        from . import ngrok as connector
    elif provider == "proxy":
        from . import proxy as connector
    else:
        raise ValueError("Provider sconosciuto")
    result = connector.access(action)
    return dict(result, provider=provider) if action == "status" else result
