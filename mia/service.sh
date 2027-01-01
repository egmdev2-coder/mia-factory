#!/bin/bash
# Optional launchd user agent, independent of the AO daemon.
set -euo pipefail
umask 077
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
domain="gui/$(id -u)"
label=local.mia.factory
plist="$HOME/Library/LaunchAgents/$label.plist"
folder="${MIA_HOME:-$HOME/.config/mia-factory}"
case "${1:-}" in
  status) launchctl print "$domain/$label"; exit;;
  stop) launchctl bootout "$domain/$label"; exit;;
  monitor|auto) ;;
  *) echo "usage: $0 monitor|auto|status|stop"; exit 2;;
esac
[[ "$(uname)" == Darwin ]] || exit 1
export PATH="$(uv tool dir --bin):$PATH"
bin="$(uv tool dir --bin)/mia"
"$bin" status >/dev/null
mkdir -p "$HOME/Library/LaunchAgents"
# Build XML safely even if a home directory contains spaces or ampersands.
uv run --no-project --python 3.12 python - "$label" "$bin" "$folder" "$plist" "$1" <<'PY'
import os, plistlib, sys
from pathlib import Path
label, binary, folder, plist, mode = sys.argv[1:]
folder = str(Path(folder).expanduser().resolve())
data = dict(Label=label, ProgramArguments=[binary, "serve"] + (["--auto"] if mode=="auto" else []),
            RunAtLoad=True, KeepAlive=True, ThrottleInterval=30,
            EnvironmentVariables={"PATH": os.environ["PATH"], "MIA_HOME": folder},
            StandardOutPath=folder+"/monitor.log", StandardErrorPath=folder+"/errors.log")
Path(plist).write_bytes(plistlib.dumps(data))
PY
plutil -lint "$plist"
if launchctl print "$domain/$label" >/dev/null 2>&1; then launchctl bootout "$domain/$label"; fi
launchctl bootstrap "$domain" "$plist"
echo "MIA $1 · http://127.0.0.1:8765"
