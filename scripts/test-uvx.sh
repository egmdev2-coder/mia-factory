#!/bin/bash
# Exercise a clean client without a clone, a user tool install, or a shared uv cache.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
source_url=${1:-"git+file://$(git rev-parse --show-toplevel)"}
sha=${2:-$(git rev-parse HEAD)}
export UV_CACHE_DIR="$tmp/cache" UV_TOOL_DIR="$tmp/tools" UV_TOOL_BIN_DIR="$tmp/bin"
export MIA_HOME="$tmp/state"
mkdir "$tmp/empty"
cd "$tmp/empty"
uvx --isolated --from "$source_url@$sha" mia setup mia > "$tmp/preview"
grep -Fq "$sha" "$tmp/preview"
test ! -e "$MIA_HOME"
uvx --isolated --from "$source_url@$sha" mia-factory setup jeeg --cli-only --apply
"$tmp/bin/mia" doctor
"$tmp/bin/mia-factory" catalog >/dev/null
test -f "$MIA_HOME/config.json"
grep -q '"node": "jeeg"' "$MIA_HOME/config.json"
# An idempotent install must leave site-specific changes intact.
echo ' ' >> "$MIA_HOME/config.json"
cp "$MIA_HOME/config.json" "$tmp/expected"
uvx --isolated --from "$source_url@$sha" mia setup jeeg --cli-only --apply >/dev/null
cmp "$MIA_HOME/config.json" "$tmp/expected"
if uvx --isolated --from "$source_url@$sha" mia setup mia --cli-only --apply; then exit 1; fi
test -z "$(ls -A)"
echo "OK: Git → uvx → persistent CLI at $sha"
