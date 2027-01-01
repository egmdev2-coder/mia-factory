"""Existing reverse proxy. The operator owns TLS, authentication and service lifecycle."""
import json
import secrets

from . import config as cfg, health
from .access import DNS, EMAIL, folder, gateway, write


def access(action):
    root = folder()
    enabled = root / "enabled.json"
    settings = root / "settings.json"
    if action == "stop":
        enabled.unlink(missing_ok=True)
        return "Accesso disabilitato in MIA. Ferma separatamente il proxy esterno."
    if action == "status":
        gate = gateway()
        return dict(enabled=bool(gate), url="https://" + gate["host"] if gate else None,
                    authentication="managed by external proxy")
    cfg.require(not enabled.exists(), "Esegui prima mia access stop.")
    if action == "setup":
        from .console import ask
        host = ask("Hostname HTTPS senza percorso", valid=DNS.fullmatch)
        email = ask("Email verificata dal proxy", valid=EMAIL.fullmatch)
        if ask("Digita SALVA per generare la chiave locale", "annulla") != "SALVA":
            return "Annullato"
        root.mkdir(mode=0o700, exist_ok=True)
        cfg.require(not root.is_symlink() and not root.stat().st_mode & 0o077, "Controlla access/")
        write(root / "proxy.key", secrets.token_hex(32).encode())
        write(settings, json.dumps(dict(provider="proxy", host=host, email=email)).encode())
        return "Configura il proxy autenticato seguendo docs/WEB.md prima di mia access start."
    cfg.require(action == "start" and health.dashboard_mode(require_access=True),
                "Controlla il servizio della dashboard aggiornata.")
    identity = json.loads(settings.read_text())
    key = root / "proxy.key"
    cfg.require(not key.stat().st_mode & 0o077, "Controlla i permessi di proxy.key.")
    identity["proof"] = key.read_text()
    write(enabled, json.dumps(identity).encode())
    cfg.require(gateway(), "Configurazione gateway non valida.")
    return "Ingresso abilitato. Verifica HTTPS e autenticazione presso il proxy esterno."
