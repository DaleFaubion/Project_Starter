#!/usr/bin/env bash
# Fast local verification runner mirroring .githooks/pre-push and .github/workflows/ci.yml.
# Usage:
#   ./scripts/run_checks.sh           # run required checks
#   ./scripts/run_checks.sh --doctor  # also verify git hooks and list optional code-health tools

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

DOCTOR=0
if [ "${1:-}" = "--doctor" ]; then
  DOCTOR=1
fi

# Prefer project venv Python when available.
PYTHON_BIN="python3"
if [ -x "$ROOT_DIR/.venv/bin/python" ]; then
  PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
elif [ -x "$ROOT_DIR/venv/bin/python" ]; then
  PYTHON_BIN="$ROOT_DIR/venv/bin/python"
fi

echo "==> Python: $($PYTHON_BIN --version) ($PYTHON_BIN)"

if [ "$DOCTOR" -eq 1 ]; then
  echo "==> Doctor: git hooks"
  HOOKS_PATH="$(git config --get core.hooksPath || true)"
  if [ "$HOOKS_PATH" = ".githooks" ]; then
    echo "    OK: core.hooksPath=.githooks"
  else
    echo "    WARN: core.hooksPath is '${HOOKS_PATH:-unset}' (run ./setup.sh)"
  fi

  echo "==> Doctor: optional code-health tools"
  for tool in ruff mypy vulture jscpd knip shellcheck; do
    if command -v "$tool" >/dev/null 2>&1; then
      echo "    OK: $tool found"
    else
      echo "    INFO: $tool not installed (see STARTER_GUIDE.md for recommended gates)"
    fi
  done
fi

echo "==> Checking shell script syntax (bash -n)"
bash -n setup.sh .githooks/pre-commit .githooks/pre-push scripts/run_checks.sh

echo "==> Checking Python script syntax (AST parse)"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" -c '
import ast, pathlib, sys
for path in sorted(pathlib.Path("scripts").glob("*.py")):
    ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
print("    OK: parsed scripts/*.py")
'

echo "==> Verifying code reading map freshness"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" scripts/generate_code_map.py --check

echo "==> Verifying doc, link, anchor, hook, and CI parity"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" scripts/check_doc_parity.py --strict

# === PROJECT CHECKS (Uncomment and customize once your stack is initialized) ===
# echo "==> Linting"
# ruff check .
# echo "==> Strict typing"
# mypy --strict src scripts
# echo "==> Tests"
# pytest -q

echo "OK: all checks passed."
