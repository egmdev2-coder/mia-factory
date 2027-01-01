"""Reject unexpected distribution names, accidental private data and missing runtime resources."""
import hashlib
from pathlib import Path
import sys
import tarfile
import tomllib
import zipfile

project = tomllib.loads(Path("pyproject.toml").read_text())["project"]
stem = project["name"].replace("-", "_") + "-" + project["version"]
folder = Path(sys.argv[1])
wheel = folder / f"{stem}-py3-none-any.whl"
source = folder / f"{stem}.tar.gz"
if set(folder.iterdir()) - {folder / ".gitignore"} != {wheel, source}:
    raise SystemExit("Expected one wheel and one sdist, in a clean directory")
required = {"mia/" + name for name in (
    "__init__.py", "__main__.py", "cli.py", "access.py", "health.py", "ngrok.py", "proxy.py", "config.py", "factory.py", "bootstrap.py",
    "github.py", "org.py", "console.py", "tracing.py", "web.py", "catalog.json", "mcp.json",
    "index.html", "service.sh")}
with zipfile.ZipFile(wheel) as z, tarfile.open(source) as t:
    wh = {i.filename for i in z.infolist() if not i.is_dir()}
    sd = {p.name.removeprefix(stem + "/") for p in t.getmembers() if p.isfile()}
    license_text = Path("LICENSE").read_bytes()
    if (z.read(stem + ".dist-info/licenses/LICENSE") != license_text or
            t.extractfile(stem + "/LICENSE").read() != license_text):
        raise SystemExit("License mismatch")
    for files in (wh, sd):
        if not required <= files:
            raise SystemExit(f"Missing package resources: {required - files}")
        for path in files - required:
            if path in {"README.md", "PKG-INFO", "pyproject.toml", "pyproject.toml.orig", "LICENSE"}:
                continue
            if path in {stem + ".dist-info/" + name for name in
                        ["METADATA", "WHEEL", "entry_points.txt", "RECORD", "licenses/LICENSE"]}:
                continue
            raise SystemExit(f"Unexpected member {path}")
    for path in required:
        if z.read(path) != t.extractfile(stem + "/" + path).read():
            raise SystemExit(f"Source mismatch: {path}")
for path in [source, wheel]:
    print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
