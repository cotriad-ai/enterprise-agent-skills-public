#!/usr/bin/env bash
# Explicit, private publication of already committed, reviewed content only.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$#" != 2 || "$2" != --private || ! "$1" =~ ^[a-zA-Z0-9._-]+/[a-zA-Z0-9._-]+$ ]]; then
  echo 'Usage: bash scripts/init_and_push_github.sh OWNER/REPOSITORY --private' >&2
  exit 2
fi
if [[ ! -d .git || -n "$(git remote)" || -n "$(git status --porcelain)" ]]; then
  echo "Requires a clean local repository with no existing remotes." >&2
  exit 1
fi
git rev-parse --verify HEAD >/dev/null
python3 -I -c 'import sympy, mpmath'
bash scripts/check.sh
gh repo create "$1" --private --source=. --remote=origin --push
