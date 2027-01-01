"""Guided terminal with typed confirmation and a non-ANSI fallback."""
import os
import re
import shutil
import sys
from . import config as cfg
from .tracing import operation, emit


def ink(text, style="96"):
    if not sys.stdout.isatty() or "NO_COLOR" in os.environ or os.environ.get("TERM") == "dumb":
        return text
    return f"\033[{style}m{text}\033[0m"


def banner(section):
    print(ink("\n◆  M I A   /   FACTORY   ▸   " + section, "1;96"))
    print(ink("   Multi agent Intelligence Architecture\n", "2"))


def ask(label, default="", valid=bool):
    while True:
        prompt = f"  {label}" + (f" [{default}]" if default else "")
        result = input(ink(prompt + " › ")).strip() or default
        if result == ":q":
            raise KeyboardInterrupt
        if valid(result):
            return result
        print(ink("  Valore non valido. Riprova o digita :q.", "93"))


def menu(label, options, default):
    print("\n" + ink(label, "1"))
    keys = list(options)
    for i, key in enumerate(keys, 1):
        print(f"  {i}  {key:<16} {options[key]}")
    value = ask("Scelta", default, lambda x: x in keys or x in map(str, range(1, len(keys)+1)))
    return value if value in keys else keys[int(value)-1]


def prompt_ready():
    cfg.require(sys.stdin.isatty() and sys.stdout.isatty(),
                "Serve un terminale interattivo. Per gli script usa setup mia o setup jeeg.")


def probe():
    print(ink("  < HOST CHECK >", "1;95"))
    for name in ("uv", "git", "brew", "gh", "ao", "claude", "codex", "agy"):
        path = shutil.which(name)
        mark = ink("●", "92") if path else ink("○", "93")
        print(f"  {mark} {name:8} {path or 'assente'}")
    print("  Verifica dei binari. Login e quote si controllano nei rispettivi client.")


def wizard(verbose=False):
    from .bootstrap import setup
    prompt_ready()
    banner("NODE SETUP")
    probe()
    current = cfg.read() if (cfg.HOME / "config.json").exists() else None
    if current:
        node, profile = current["node"], current["profile"]
        print(f"\n  Profilo esistente · {node} / {profile}. Configurazione preservata.")
    else:
        node = menu("01 / Nodo", {"mia": "controller · coda e dashboard", "jeeg": "worker remoto"}, "mia")
        profile = menu("02 / Profilo", {k: f"{len(v)} ruoli" for k,v in cfg.CAT["profiles"].items()},
                       "data-platform")
    mode = menu("03 / Componenti", {"full":"macOS ARM · AO e CLI dei provider",
                                    "cli":"solo CLI MIA e configurazione locale"}, "full")
    plan = setup(node, profile, cli_only=mode == "cli")
    print(ink("\n04 / Piano", "1;95"))
    print(f"  Nodo      {node.upper()}    ·    {profile}\n  Origine   {plan['source']}")
    print(f"  Tool      {', '.join(plan['tools'])}\n  Stato     {cfg.HOME}")
    if mode == "full":
        print("  Diagnostica finale inclusa · verifica della sessione GitHub con gh api user.")
    print("  Nessun login, tunnel, avvio di agenti o invio automatico.")
    if ask("Digita INSTALLA per procedere", "annulla") != "INSTALLA":
        print("  Annullato. Nessuna installazione.")
        return
    with operation("setup", verbose, node=node):
        result = setup(node, profile, True, mode == "cli")
    print(ink("\n  ✓  CLI installata  " + result["bin"], "92"))
    if mode == "full":
        print("  Per attivare AO come servizio utente · mia service ao-install")
        print("  Controller in osservazione · mia service monitor" if node == "mia" else
              "  Worker · verifica i login locali, poi abbina JEEG ad AO.")
    else:
        print("  Prossimo comando · mia doctor")


def configure(verbose=False):
    prompt_ready()
    c = cfg.read()
    cfg.require(c["node"] == "mia", "La coda e le regole si configurano sul controller MIA.")
    banner("CONTROL ROOM")
    print("  Invio accetta il valore proposto. :q annulla. Nessuna credenziale richiesta.")
    original = (cfg.HOME / "config.json").read_bytes()
    choices = {"fleet":"posti simultanei per nodo", "route":"nodo e modello per ruolo",
               "target":"aggiungi un repository o modifica ruoli e assegnatario"}
    action = menu("01 / Sezione", choices, "target")
    if action == "fleet":
        for node, cap in c["nodes"].items():
            c["nodes"][node] = int(ask(f"Posti {node.upper()} (1–8)", str(cap), lambda x: x in list("12345678")))
        print("  Capacità proposta", c["nodes"])
    elif action == "route":
        role = menu("02 / Ruolo", {r: cfg.CAT["roles"][r][1] for r in c["roles"]}, c["roles"][0])
        base = cfg.CAT["roles"][role][0]
        node = menu("03 / Esecutore", {k: f"{v} posti" for k,v in c["nodes"].items()},
                    c["routes"].get(role, base))
        model = ask("ID modello disponibile nel provider, - per default AO", c["models"].get(role) or "-",
                    lambda v: v == "-" or re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:/-]{0,99}", v))
        c["routes"][role] = node
        if model == "-":
            c["models"].pop(role, None)
        else:
            c["models"][role] = model
        print(f"  {role} → {node.upper()} · {cfg.CAT['roles'][role][1]} · {model}")
    else:
        def valid_repo(value):
            try:
                return bool(cfg.repo_id(value.lower()))
            except ValueError:
                return False
        repo = ask("GitHub · owner/repo", valid=valid_repo).lower()
        t = c["targets"].setdefault(repo, {"ci": {}, "reconcile_merged": True})
        t["assignee"] = ask("Login assegnatario", t.get("assignee", ""),
                             lambda x: re.fullmatch("[a-zA-Z0-9-]{1,39}", x))
        print("  Disponibili · " + "  ".join(c["roles"]))
        roles = ask("Ruoli separati da spazi", " ".join(t.get("roles") or [c["roles"][0]]),
                    lambda x: bool(x.split()) and set(x.split()) <= set(c["roles"]))
        t["roles"] = list(dict.fromkeys(roles.split()))
        print(f"  {repo}  @{t['assignee']}   {' / '.join(t['roles'])}")
        print("  Il clone e le label si preparano separatamente. Verifica le issue già pronte.")
    print(ink("  Le modifiche valgono dal prossimo ciclo. Se il controller è in auto, usa prima mia pause.", "93"))
    if ask("Digita SALVA per confermare", "annulla") != "SALVA":
        print("  Nessuna modifica.")
        return
    with operation("configure", verbose, step=action):
        path = cfg.HOME / "config.json"
        cfg.require(path.read_bytes() == original, "Configurazione aggiornata da un altro processo. Riprova.")
        cfg.put(path, c)
        emit("config.saved", step=action)
    print(ink("  ✓ Configurazione salvata. Verifica con mia status.", "92"))
