"""Private per-user inventory. The source checkout is never a state directory."""
import hashlib
from .tracing import emit, span
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).parent
CAT = json.loads((ROOT / "catalog.json").read_text())
HOME = Path(os.environ.get("MIA_HOME", "~/.config/mia-factory")).expanduser().resolve()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def put(path, obj):
    tmp = path.with_suffix(".tmp")
    with tmp.open("x") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")
    tmp.replace(path)


def run(*args, parse=False, timeout=45, env=None):
    # Subcommands are selected by the controller. Never log argv, output or environment.
    with span("process", tool=args[0], step=args[1] if args[1] != "-C" else "remote"):
        return _run(*args, parse=parse, timeout=timeout, env=env)


def _run(*args, parse=False, timeout=45, env=None):
    p = subprocess.run(args, text=True, capture_output=True, timeout=timeout, env=env)
    emit("process.exit", "warning" if p.returncode else "debug", code=p.returncode)
    if p.returncode:
        # Never pass provider output, tokens or issue contents to the dashboard.
        raise RuntimeError(f"{args[0]} {args[1]}: exit {p.returncode}. Verifica accesso e versione.")
    return json.loads(p.stdout) if parse else p.stdout.strip()


def repo_id(repo):
    require(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,38}/[a-z0-9_.-]{1,100}", repo)
            and repo.split("/")[1] not in {".", ".."},
            "Usare owner/repo GitHub in minuscolo")
    return "mia-" + hashlib.sha256(repo.encode()).hexdigest()[:16]


def init(node, profile):
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    file = HOME / "config.json"
    if file.exists():
        cfg = read()
        require((cfg["node"], cfg["profile"]) == (node, profile),
                "Profilo già inizializzato. Usa un altro MIA_HOME.")
        return
    put(file, {"node": node, "profile": profile, "nodes": {"mia": 1, "jeeg": 1},
               "roles": CAT["profiles"][profile], "models": {}, "routes": {},
               "targets": {}, "mcp": json.loads((ROOT / "mcp.json").read_text())})


def read():
    f = HOME / "config.json"
    require(f.is_file(), "Esegui prima mia init mia oppure mia init jeeg")
    c = json.loads(f.read_text())
    require(c["node"] in c["nodes"] and "mia" in c["nodes"], "Nodo non registrato")
    for n, cap in c["nodes"].items():
        require(re.fullmatch("[a-z][a-z0-9-]{0,30}", n) and n != "cloud"
                and type(cap) is int and 1 <= cap <= 8, "Nodo o capacità non validi")
    require(set(c["roles"]) <= CAT["roles"].keys(), "Ruolo sconosciuto")
    for role, node in c["routes"].items():
        require(role in CAT["roles"] and node in c["nodes"], "Routing non valido")
    for org, spec in c.get("organizations", {}).items():
        require(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,38}", org) and isinstance(spec, dict)
                and isinstance(spec.get("client"), str) and type(spec.get("installation")) is int,
                "Configurazione organizzazione non valida")
    for repo, t in c["targets"].items():
        repo_id(repo)
        require(re.fullmatch(r"[a-zA-Z0-9-]{1,39}", t["assignee"]), "Assegnatario non valido")
        require(set(t["roles"]) <= set(c["roles"]), "Ruoli fuori profilo")
    return c


def target(c, repo):
    require(repo in c["targets"], "Repository non abilitato")
    return c["targets"][repo]


def register(c, repo, assignee, roles):
    repo_id(repo)
    require(repo not in c["targets"], "Target presente. Modifica config.json esplicitamente.")
    require(re.fullmatch("[a-zA-Z0-9-]{1,39}", assignee), "Login GitHub errato")
    require(roles and set(roles) <= set(c["roles"]), "Usa ruoli del profilo attivo")
    c["targets"][repo] = {"assignee": assignee, "roles": roles, "ci": {}, "reconcile_merged": True}
    put(HOME / "config.json", c)


def bind(path):
    path = Path(path).resolve()
    remote = run("git", "-C", str(path), "remote", "get-url", "origin")
    match = re.fullmatch(r"(?:git@github\.com:|https://github\.com/|ssh://git@github\.com/)([^/]+/[^/]+)", remote)
    require(match, "Serve un remote GitHub origin senza credenziali nell'URL")
    repo = match[1].removesuffix(".git").lower()
    require(Path(run("git", "-C", str(path), "rev-parse", "--show-toplevel")).resolve() == path,
            "Seleziona la radice del clone")
    project = repo_id(repo)
    marker = HOME / (project + ".path")
    if marker.exists():
        require(marker.read_text() == str(path), "Binding già esistente su un altro percorso")
        run("ao", "project", "get", project, "--json", parse=True)
    else:
        run("ao", "project", "add", "--id", project, "--path", str(path),
            "--worker-agent", "codex", "--orchestrator-agent", "claude-code", timeout=120)
        marker.write_text(str(path))
    print(repo, project)


def mcp(c, role, names, client):
    require(role in c["roles"], "Ruolo inattivo")
    result = {}
    for name in names:
        spec = c["mcp"][name]
        require(role in spec["roles"], "MCP non ammesso per il ruolo")
        kind, url = spec["type"], spec["url"]
        u = urlsplit(url)
        require(re.fullmatch("[a-z][a-z0-9_-]*", name) and "REPLACE_ME" not in url
                and not u.username and not u.password and u.hostname and not u.fragment
                and (u.scheme == "https" or (u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost")))
                and kind in ("sse", "http"), "Correggi endpoint e trasporto in config.json")
        if client == "codex":
            require(kind == "http", "Codex richiede Streamable HTTP")
            result[name] = url
        else:
            result[name] = {"type": kind, "url": url}
    if client == "codex":
        return "\n".join(f"[mcp_servers.{k}]\nurl = {json.dumps(v)}" for k, v in result.items())
    return json.dumps({"mcpServers": result}, indent=2)
