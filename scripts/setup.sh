#!/bin/bash
# Non-interactive package setup. Provider sign-in and remote access are separate.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
case "${1:-}" in mia|jeeg) node=$1;; *) echo "usage: $0 mia|jeeg [--apply]" >&2; exit 2;; esac
case "${2:-}" in ''|--apply) ;; *) exit 2;; esac
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
echo "Plan $node: git gh uv · Python 3.12 · AO 0.16.3 · Claude Code · Codex · agy · mia"
echo "No login, cloud tunnel, worker, CI retry or automatic dispatch will be enabled."
if [[ "${2:-}" != --apply ]]; then echo "Preview. Add --apply to install."; exit 0; fi
[[ "$(uname)" == Darwin && "$(uname -m)" == arm64 ]] || { echo "Use a native Apple Silicon terminal"; exit 1; }
[[ "$(id -u)" != 0 ]] || { echo "Run without sudo"; exit 1; }
command -v brew >/dev/null || { echo "Install Homebrew from https://brew.sh first"; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for cmd in gh uv; do command -v "$cmd" >/dev/null || brew install "$cmd"; done
git --version || { echo 'Install Apple Command Line Tools with xcode-select --install'; exit 1; }
command -v claude >/dev/null || brew install --cask claude-code
command -v codex >/dev/null || brew install --cask codex
if ! command -v agy >/dev/null; then
  curl --proto '=https' --proto-redir '=https' -fsSL https://antigravity.google/cli/install.sh -o "$tmp/agy.sh"
  bash "$tmp/agy.sh"
fi
if ! command -v ao >/dev/null; then
  curl --proto '=https' --proto-redir '=https' -fsSL https://orchestrator.inc/cli/install.sh -o "$tmp/ao.sh"
  sh "$tmp/ao.sh" --version 0.16.3
fi
uv python install 3.12
uv tool install --python 3.12 --reinstall .
export PATH="$(uv tool dir --bin):$PATH"
mia init "$node"
mia doctor
echo 'If needed add ~/.local/bin and your uv tool bin to PATH. Restart the shell after agy setup.'
echo 'Next: docs/SETUP.md (sign-in, AO service, project registration, phone).'
