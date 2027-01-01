#!/bin/bash
# Compatibility entry point for users with an existing checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v uvx >/dev/null; then
  if [[ " $* " == *" --apply "* ]] && command -v brew >/dev/null; then
    brew install uv
  else
    echo 'Install uv with brew install uv' >&2
    exit 1
  fi
fi
exec uvx --isolated --from . mia setup "$@"
