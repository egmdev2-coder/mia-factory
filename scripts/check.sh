#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
for s in scripts/*.sh mia/*.sh; do bash -n "$s"; done
python3 -m unittest discover -s tests -v
python3 -m mia catalog >/dev/null
bash scripts/setup.sh mia
bash scripts/setup.sh jeeg
if command -v node >/dev/null; then node tests/test_dashboard.cjs; fi
