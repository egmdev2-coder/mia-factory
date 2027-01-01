import argparse
import json
import os
from contextlib import nullcontext
from importlib.metadata import version, PackageNotFoundError
from . import DISTRIBUTION, health, tracing
import shutil
import subprocess
from contextlib import closing
from . import factory as f, github, web
from .config import CAT, HOME, bind, init, mcp, read, register, require, target


def parser():
    p = argparse.ArgumentParser(prog="mia", description="Multi agent Intelligence Architecture")
    try:
        release = version(DISTRIBUTION)
    except PackageNotFoundError:
        release = "source"
    p.add_argument("--version", action="version", version=f"MIA {release}")
    p.add_argument("--trace", action="store_true", help="Eventi strutturati anche su stderr")
    p.add_argument("--no-color", action="store_true", help="Disabilita i colori")
    commands = p.add_subparsers(dest="cmd", required=True)
    def sub(name, help_text):
        return commands.add_parser(name, help=help_text)
    s = sub("setup", "Setup guidato. Con il nodo esplicito mostra il piano fino a --apply")
    s.add_argument("node", nargs="?", choices=["mia", "jeeg"])
    s.add_argument("--profile", default="data-platform", choices=CAT["profiles"])
    s.add_argument("--apply", action="store_true", help="Installa e inizializza il nodo")
    s.add_argument("--cli-only", action="store_true", help="Solo CLI persistente e configurazione")
    from .access import PROVIDERS
    s = sub("access", "Accesso locale o remoto alla dashboard")
    s.add_argument("action", choices=["providers", "onboard", "setup", "start", "status", "stop"])
    s.add_argument("--provider", choices=PROVIDERS, help="Disponibile per setup e onboard")
    sub("configure", "Configurazione interattiva di repository, capacità e modelli")
    s = sub("logs", "Leggi il registro locale e filtra per trace")
    s.add_argument("-n", "--limit", type=int, default=30)
    s.add_argument("-f", "--follow", action="store_true")
    s.add_argument("--level", choices=tracing.LEVELS, default="debug")
    s.add_argument("--trace-id")
    s.add_argument("--json", action="store_true", help="Un evento JSON per riga")
    s = sub("service", "Gestisci il LaunchAgent di MIA su macOS")
    s.add_argument("action", choices=["monitor", "auto", "status", "stop", "ao-install"])
    s = sub("init", "Crea configurazione privata")
    s.add_argument("node", choices=["mia", "jeeg"])
    s.add_argument("--profile", default="data-platform", choices=CAT["profiles"])
    s = sub("doctor", "Percorsi e prerequisiti locali")
    s.add_argument("--full", action="store_true", help="Controlla client, sessione, login GitHub e servizi")
    s.add_argument("--json", action="store_true", help="Risultati strutturati")
    sub("catalog", "Agenti, skill e profili")
    sub("bind", "Registra un clone su questo nodo").add_argument("path")
    s = sub("org", "Osserva i repository di una organizzazione tramite GitHub App")
    s.add_argument("action", choices=["setup", "connect", "status", "disconnect"])
    s.add_argument("name")
    s = sub("target", "Abilita una singola destinazione")
    s.add_argument("repo")
    s.add_argument("assignee")
    s.add_argument("roles", nargs="+")
    s = sub("mcp", "Stampa un frammento di configurazione senza installarlo")
    s.add_argument("role")
    s.add_argument("servers", nargs="+")
    s.add_argument("--client", choices=["claude", "codex"], default="claude")
    for cmd in ["sync", "status", "pause", "resume"]:
        sub(cmd, "Stato della coda MIA")
    for cmd in ["dispatch", "resolve", "retry-ci", "history"]:
        s = sub(cmd, "Usa il numero della issue o, per retry-ci, il run ID")
        s.add_argument("repo")
        s.add_argument("number", type=int)
        if cmd == "resolve":
            s.add_argument("action", choices=["done", "requeue"])
            s.add_argument("--note", required=True)
        elif cmd != "history":
            s.add_argument("--apply", action="store_true", help="Conferma esecuzione")
    s = sub("serve", "Dashboard locale e polling GitHub")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--interval", type=int, default=180)
    s.add_argument("--auto", action="store_true", help="Avvia le issue assegnate e autorizzate")
    return p


def execute(a):
    if a.cmd == "logs":
        require(1 <= a.limit <= 10000, "Limite da 1 a 10000")
        for row in tracing.tail(a.limit, a.level, a.trace_id, a.follow):
            print(json.dumps(row) if a.json else tracing.show(row), flush=True)
        return
    if a.cmd == "access":
        from .access import access
        return access(a.action, a.provider)
    if a.cmd == "configure":
        from .console import configure
        return configure(a.trace)
    if a.cmd == "setup" and not a.node:
        require(not a.apply and not a.cli_only and a.profile == "data-platform",
                "Con opzioni esplicite indica il nodo mia o jeeg")
        from .console import wizard
        return wizard(a.trace)
    if a.cmd == "setup":
        from .bootstrap import setup
        return setup(a.node, a.profile, a.apply, a.cli_only)
    if a.cmd == "service":
        from .bootstrap import service
        return service(a.action)
    if a.cmd == "init":
        init(a.node, a.profile)
        return str(HOME)
    if a.cmd == "catalog":
        return CAT
    if a.cmd == "doctor":
        if a.full:
            rows = health.report()
            return rows if a.json else health.print_report(rows)
        tools = ["gh", "git", "uv", "ao", "claude", "codex", "agy"]
        return {"config": str(HOME), "paths": {k: shutil.which(k) for k in tools}}
    c = read()
    if a.cmd == "bind":
        return bind(a.path)
    if a.cmd == "mcp":
        return mcp(c, a.role, a.servers, a.client)
    require(c["node"] == "mia", "Avvia il controller solo su MIA")
    if a.cmd == "target":
        return register(c, a.repo.lower(), a.assignee, a.roles)
    if a.cmd == "serve":
        require(a.interval >= 60 and 1024 <= a.port <= 65535, "Intervallo minimo 60s, porta 1024–65535")
        return web.serve(a.port, a.auto, a.interval, a.trace)
    with closing(f.database()) as db:
        if a.cmd == "org":
            from .org import manage
            return manage(db, c, a.action, a.name)
        if a.cmd == "sync":
            failed = f.sync(db, c)
            require(not failed, "Sync incompleta: " + ", ".join(failed))
        if a.cmd in ("pause", "resume"):
            f.switch(db, a.cmd == "pause")
        if hasattr(a, "repo"):
            a.repo = a.repo.lower()
            target(c, a.repo)
            require(a.number > 0, "ID non valido")
            if a.cmd == "dispatch":
                return f.dispatch(db, c, a.repo, a.number, a.apply)
            if a.cmd == "resolve":
                f.resolve(db, a.repo, a.number, a.action, a.note)
            if a.cmd == "history":
                return [dict(r) for r in db.execute(
                    "SELECT * FROM history WHERE repo=? AND n=? ORDER BY rowid", (a.repo, a.number))]
            if a.cmd == "retry-ci":
                return github.retry(c, a.repo, a.number, a.apply)
        return f.report(db, c)


def main():
    os.umask(0o077)
    try:
        a = parser().parse_args()
        if a.no_color:
            os.environ["NO_COLOR"] = "1"
        track = a.cmd in {"access", "org", "sync", "resolve", "pause", "resume", "target", "bind", "service", "serve"} or getattr(a, "apply", False)
        track = track or (a.cmd == "doctor" and a.full and a.trace)
        scope = tracing.operation(a.cmd, a.trace) if track else nullcontext()
        with scope:
            result = execute(a)
        if result is not None:
            print(result if isinstance(result, str) else json.dumps(result, indent=2, ensure_ascii=False))
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"MIA: {e.cmd[0]} terminato con codice {e.returncode}") from None
    except subprocess.TimeoutExpired as e:
        raise SystemExit(f"Timeout {e.cmd[0]}. Prima di riprovare controlla mia status.") from None
    except (ValueError, KeyError, OSError, RuntimeError, f.sqlite3.Error) as e:
        raise SystemExit(f"MIA: {e}") from None
    except (KeyboardInterrupt, EOFError):
        raise SystemExit(130) from None
