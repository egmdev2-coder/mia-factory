#!/bin/bash
# Test a named requirement without adding real indexes, publishing, or using a local source path.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
version=$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])')
if [[ $# == 0 ]]; then
  packages="$tmp/packages"
  uv build --no-sources --out-dir "$packages"
else
  packages=$(cd "$1" && pwd)
fi
python3 scripts/check-dist.py "$packages"
export UV_CACHE_DIR="$tmp/cache" UV_TOOL_DIR="$tmp/tools" UV_TOOL_BIN_DIR="$tmp/bin"
export UV_OFFLINE=1 UV_NO_INDEX=1 UV_FIND_LINKS="$packages" MIA_HOME="$tmp/state"
mkdir "$tmp/empty"
cd "$tmp/empty"
tool="mia-jeeg@$version"
uvx --isolated "$tool" setup mia > "$tmp/preview"
grep -Fq "mia-jeeg==$version" "$tmp/preview"
test ! -e "$MIA_HOME"
uvx --isolated "$tool" setup mia --cli-only --apply
"$tmp/bin/mia" --version | grep -F "$version"
"$tmp/bin/mia-jeeg" --version | grep -F "$version"
"$tmp/bin/mia-factory" catalog >/dev/null
"$tmp/bin/mia" --trace pause
"$tmp/bin/mia" logs --json | grep -F '"pause.ok"'
"$tmp/bin/mia" resume
"$tmp/bin/mia" org setup sample | grep -F "organizations/sample/settings/apps/new"
test -d "$MIA_HOME/github"
test -z "$(ls -A)"
echo "OK: index → uvx → persistent mia-jeeg==$version"
