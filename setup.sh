#!/usr/bin/env bash
# Project bootstrap: activates versioned git hooks, ensures scripts are executable,
# and verifies basic prerequisites.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

chmod +x setup.sh .githooks/pre-commit .githooks/pre-push scripts/run_checks.sh

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 is required." >&2
  exit 1
fi

python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)' || {
  echo "ERROR: Python 3.9+ is required (found $(python3 --version))." >&2
  exit 1
}

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git config core.hooksPath .githooks
  echo "OK: Activated git hooks (core.hooksPath=.githooks)."
else
  echo "INFO: Not a git repository yet. Run 'git init && ./setup.sh' to activate .githooks."
fi

echo "Next step: ./scripts/run_checks.sh --doctor"
