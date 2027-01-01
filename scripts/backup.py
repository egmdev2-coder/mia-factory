"""Portable private state. Does not export credentials, checkouts, AO or absolute clone paths."""
import argparse
import json
import os
import sqlite3
from pathlib import Path
from contextlib import closing

os.umask(0o077)
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("command", choices=["export", "restore"])
p.add_argument("folder", type=Path)
args = p.parse_args()
home = Path(os.environ.get("MIA_HOME", "~/.config/mia-factory")).expanduser().resolve()
folder = args.folder.expanduser().resolve()
root = Path(__file__).resolve().parents[1]
if folder.is_relative_to(root) or home.is_relative_to(root):
    raise SystemExit("Never store private backups or state in the checkout.")
src, dst = (home, folder) if args.command == "export" else (folder, home)
cfg = json.loads((src / "config.json").read_text())
db = src / "queue.sqlite"
if args.command == "restore" and (src / "format").read_text() != "mia-v1":
    raise SystemExit("Unknown backup format")
if dst.exists() and any(dst.iterdir()):
    raise SystemExit("Destination must be new or empty.")
dst.mkdir(mode=0o700, parents=True, exist_ok=True)
if db.is_file():
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as reader, closing(
        sqlite3.connect(dst / "queue.sqlite")
    ) as writer:
        reader.backup(writer)
        if writer.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SystemExit("Bad backup")
        if args.command == "restore":
            with writer:
                writer.execute("INSERT OR REPLACE INTO switches VALUES('pause',1)")
                writer.execute("DELETE FROM snapshots")
                if writer.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='inventory'").fetchone():
                    writer.execute("DELETE FROM inventory")
(dst / "config.json").write_text(json.dumps(cfg, indent=2))
if args.command == "export":
    (dst / "format").write_text("mia-v1")
print("OK", dst)
