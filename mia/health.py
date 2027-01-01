"""Bounded local checks. Never return raw subprocess output or queue contents."""
import http.client
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import time

from . import config as cfg
from .tracing import emit

DASHBOARD = "http://127.0.0.1:8765"


def capture(*args, timeout=10):
    try:
        p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=timeout, text=True, errors="replace")
        if p.returncode == 0:
            return p.stdout
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None


def gui():
    return platform.system() == "Darwin" and capture(
        "/bin/launchctl", "print", f"gui/{os.getuid()}") is not None


def brew_access():
    prefix = capture("brew", "--prefix")
    if prefix and Path(prefix.strip()).is_absolute():
        base = Path(prefix.strip())
        try:
            return base.stat().st_uid == os.getuid() and os.access(base / "bin", os.W_OK)
        except OSError:
            pass
    return False


def version(tool):
    raw = capture(tool, "--version")
    if raw is None and tool == "claude":
        time.sleep(0.5)
        raw = capture(tool, "--version")
    value = re.search(r"\b\d+\.\d+\.\d+\b", raw or "")
    return value.group() if value else None


def ao_build(binary):
    raw = capture(str(binary), "--version")
    match = re.search(r"\bao version (\d+\.\d+\.\d+) commit ([a-f0-9]{7,40})\b", raw or "")
    return match.groups() if match else None


def ao_state():
    try:
        state = json.loads(capture("ao", "service", "status", "--json") or "{}")
        if (isinstance(state, dict) and isinstance(state.get("daemon"), dict)
                and isinstance(state.get("installed"), bool) and isinstance(state.get("loaded"), bool)):
            return state
    except ValueError:
        pass
    return {}


def running(state):
    return bool(state and state["installed"] and state["loaded"] and state["daemon"].get("state") == "ready")


def dashboard_mode(require_access=False):
    conn = http.client.HTTPConnection("127.0.0.1", 8765, timeout=2)
    try:
        conn.request("GET", "/state")
        res = conn.getresponse()
        if require_access and res.getheader("X-MIA-Access") != "v1":
            return None
        if res.status == 200:
            state = json.loads(res.read(8 * 1024 * 1024))
            if isinstance(state, dict) and isinstance(state.get("auto"), bool) and "nodes" in state:
                return "auto" if state["auto"] else "monitor"
    except (OSError, ValueError, http.client.HTTPException):
        pass
    finally:
        conn.close()
    return None


def report():
    checks = []

    def add(name, passed, detail):
        checks.append(dict(check=name, ok=bool(passed), detail=detail))
        emit("doctor.check", "info" if passed else "warning", step=name)

    mac = platform.system() == "Darwin"
    add("host", mac and platform.machine() == "arm64", f"{platform.system()} {platform.machine()}")
    if mac:
        active = gui()
        add("session", active, "GUI attiva" if active else "Accedi al desktop macOS con questo utente.")
        brew_ok = brew_access()
        add("brew", brew_ok, "Proprietario e bin scrivibile" if brew_ok else
            "Verifica brew --prefix e i permessi prima di installare nuovi client.")
    for tool in ("git", "uv", "gh", "claude", "codex", "agy"):
        release = version(tool) if shutil.which(tool) else None
        add(tool, release, release or f"Verifica {tool} --version e il PATH.")
    try:
        config = cfg.read()
    except (OSError, KeyError, TypeError, ValueError):
        config = {}
    if config.get("organizations"):
        from .org import key_path
        keys = all(key_path(name).is_file() for name in config["organizations"])
        add("github-app", keys, "Verifica la sincronizzazione con mia org status NOME" if keys else
            "Verifica le chiavi della GitHub App sul controller.")
    if not config.get("organizations") or config.get("targets"):
        auth = bool(capture("gh", "api", "--hostname", "github.com", "user", "--jq", ".login"))
        add("github", auth, "Login attivo, verifica i permessi sui target" if auth else
            "Controlla gh auth status e la connessione a GitHub.")
    build = ao_build("ao")
    add("ao", build, " ".join(build) if build else "Verifica ao --version.")
    state = ao_state() if build else {}
    bundled = Path.home() / ".ao/host/current/resources/daemon/ao"
    if bundled.is_file() and build:
        same = ao_build(bundled) == build
        add("ao-launcher", same, "Versione e commit coincidono con AO gestito" if same else
            "Verifica which -a ao e ao doctor prima di affidare incarichi.")
    if state:
        for field in ("installed", "loaded"):
            add("ao-" + field, state[field], "Sì" if state[field] else "No")
        ready = state["daemon"].get("state") == "ready"
        add("ao-daemon", ready, "Pronto" if ready else "Verifica ao service status.")
    else:
        add("ao-service", False, "Stato non disponibile. Verifica ao service status --json.")
    node = config.get("node")
    add("config", node, node or "Controlla MIA_HOME o ripeti il setup.")
    if node == "mia":
        mode = dashboard_mode()
        add("dashboard", mode, mode or "Non raggiungibile. Controlla mia service status.")
    return checks


def print_report(rows):
    from .console import banner, ink
    banner("NODE CHECK")
    for row in rows:
        badge = ink(" OK ", "92") if row["ok"] else ink("WARN", "93")
        print(f"  {badge}  {row['check']:<15} {row['detail']}")
    print("\n  Login dei provider e quote si verificano nei rispettivi client.")


def install_ao():
    state = ao_state()
    cfg.require(state, "Stato AO sconosciuto. Controlla ao service status --json.")
    if running(state):
        return "AO già attivo. Nessuna modifica."
    cfg.require(state["daemon"].get("state") == "stopped" and not state["loaded"],
                "AO già avviato o in stato incerto. Controlla ao service status e AO Desktop.")
    subprocess.run(["ao", "service", "install"], check=True, timeout=90)
    cfg.require(running(ao_state()), "AO non risulta pronto. Verifica ao service status.")
    return "AO installato, caricato e pronto."
