"""Install the exact source selected by uvx, even from an empty directory."""
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from importlib.metadata import distribution
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import DISTRIBUTION, config as cfg, health
from .tracing import span

AO_VERSION = "0.16.3"


def source():
    dist = distribution(DISTRIBUTION)
    direct = dist.read_text("direct_url.json")
    if direct is None:
        # PEP 610 intentionally omits this file for name-based index installs.
        cfg.require(re.fullmatch(r"[0-9]+(?:[.][0-9]+){2}", dist.version), "Versione indice non valida")
        return f"{DISTRIBUTION}=={dist.version}"
    info = json.loads(direct)
    url = info.get("url", "")
    parsed = urlsplit(url)
    vcs = info.get("vcs_info", {})
    if vcs.get("vcs") == "git":
        sha = vcs["commit_id"]
        cfg.require(re.fullmatch(r"[a-f0-9]{40}", sha) and parsed.scheme in {"https", "file"}
                    and not (parsed.username or parsed.password or parsed.query or parsed.fragment),
                    "Origine Git non supportata. Usa un URL HTTPS senza credenziali.")
        return f"git+{url}@{sha}"
    if parsed.scheme == "file" and not parsed.netloc:
        path = Path(unquote(parsed.path))
        cfg.require(path.is_absolute() and path.exists(), "Origine locale non disponibile")
        return str(path)
    raise ValueError("Avvia con uvx --from git+https://github.com/egmdev2-coder/mia-factory.git mia setup …")


def install_dependencies():
    cfg.require(platform.system() == "Darwin" and platform.machine() == "arm64",
                "Il setup completo richiede macOS Apple Silicon. Per la CLI usa --cli-only.")
    cfg.require(os.getuid() != 0, "Esegui il setup senza sudo")
    cfg.require(shutil.which("brew"), "Installa Homebrew da https://brew.sh")
    subprocess.run(["git", "--version"], check=True)
    missing = [args for tool, args in (("gh", ["gh"]), ("claude", ["--cask", "claude-code"]),
                                        ("codex", ["--cask", "codex"])) if not shutil.which(tool)]
    if missing:
        cfg.require(health.brew_access(), "Controlla proprietario Homebrew e permessi di bin. "
                    "Installa i client mancanti con il proprietario di Homebrew, senza sudo.")
    for package in missing:
        subprocess.run(["brew", "install", *package], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, url, shell, opts in (
            ("agy", "https://antigravity.google/cli/install.sh", "bash", []),
            ("ao", "https://orchestrator.inc/cli/install.sh", "sh", ["--version", AO_VERSION]),
        ):
            if not shutil.which(name):
                path = Path(tmp) / (name + ".sh")
                subprocess.run(["curl", "--proto", "=https", "--proto-redir", "=https",
                                "-fsSL", url, "-o", str(path)], check=True)
                subprocess.run([shell, str(path), *opts], check=True)


def check_bins(bindir, tools):
    """Refuse collisions before installing providers. Never force-replace user tools."""
    for name in ("mia", "mia-factory", DISTRIBUTION):
        entry = bindir / name
        if entry.is_symlink():
            target = entry.resolve()
            if target == (tools / DISTRIBUTION / "bin" / name).resolve():
                continue
            if target == (tools / "mia-factory" / "bin" / name).resolve():
                raise ValueError("CLI precedente rilevata. Verifica uv tool list, ferma il servizio "
                                 "se attivo, salva MIA_HOME, poi esegui uv tool uninstall mia-factory "
                                 "e ripeti il setup. Vedi docs/SETUP.md.")
        cfg.require(not entry.exists() and not entry.is_symlink(),
                    f"Comando già presente in {entry}. Controlla il proprietario prima di procedere.")


def setup(node, profile, apply=False, cli_only=False):
    origin = source()
    plan = {"node": node, "profile": profile, "source": origin, "state": str(cfg.HOME),
            "tools": ["mia", "mia-factory", DISTRIBUTION] if cli_only else
                     ["gh", "claude", "codex", "agy", f"ao {AO_VERSION} se assente", "mia", "mia-factory", DISTRIBUTION],
            "automatic_dispatch": False, "remote_access_enabled_by_setup": False}
    if not apply:
        return {**plan, "mode": "preview", "next": "Aggiungi --apply per installare"}
    if (cfg.HOME / "config.json").exists():
        c = cfg.read()
        cfg.require((c["node"], c["profile"]) == (node, profile),
                    "Nodo o profilo diverso. Usa un altro MIA_HOME.")
    os.environ["PATH"] = f"{Path.home()}/.local/bin:/opt/homebrew/bin:/usr/local/bin:" + os.environ["PATH"]
    cfg.require(shutil.which("uv"), "Installa uv e rendilo disponibile nel PATH")
    bindir = Path(subprocess.check_output(["uv", "tool", "dir", "--bin"], text=True).strip())
    tools = Path(subprocess.check_output(["uv", "tool", "dir"], text=True).strip())
    check_bins(bindir, tools)
    if not cli_only:
        with span('setup.dependencies'):
            install_dependencies()
    version = f"{sys.version_info.major}.{sys.version_info.minor}" if cli_only else "3.12"
    with span("setup.install"):
        subprocess.run(["uv", "tool", "install", "--python", version, "--reinstall", origin], check=True)
    cli = str(bindir / "mia")
    with span("setup.init", node=node):
        subprocess.run([cli, "init", node, "--profile", profile], check=True)
    subprocess.run([cli, "doctor"] + ([] if cli_only else ["--full"]), check=True)
    return {**plan, "mode": "installed", "bin": cli,
            "next": "Controlla PATH, accessi provider e pairing AO. Vedi docs/SETUP.md"}


def service(action):
    cfg.require(platform.system() == "Darwin", "Il servizio launchd richiede macOS")
    if action in ("monitor", "auto", "ao-install"):
        cfg.require(os.getuid() != 0 and health.gui(),
                    "Serve la sessione desktop di questo utente. Accedi al Mac e riprova senza sudo.")
    if action == "ao-install":
        return health.install_ao()
    if action in ("monitor", "auto"):
        cfg.require(cfg.read()["node"] == "mia", "Solo MIA può avviare il controller")
    subprocess.run(["/bin/bash", str(cfg.ROOT / "service.sh"), action], check=True)
    if action in ("monitor", "auto"):
        for _ in range(20):
            if health.dashboard_mode() == action:
                return f"MIA {action} · {health.DASHBOARD}"
            time.sleep(0.5)
        raise RuntimeError("Dashboard non confermata. Controlla mia service status e la porta 8765.")
