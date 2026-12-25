#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
if ! python3 -c 'import importlib.util,sys; sys.exit(not importlib.util.find_spec("sympy"))'; then
  echo "SymPy is absent. Symbolic tests will be skipped. See README.md for the full suite." >&2
fi
if command -v actionlint >/dev/null 2>&1; then
  actionlint .github/workflows/checks.yml
fi
python3 -m tooling.build
python3 tooling/mcp_policy.py
python3 -m unittest discover -s tests
