# Scripts Guidelines

Global rules live in [AGENTS.md](../AGENTS.md); doc-sync matrix lives in [sync-docs-and-ci](../.agents/skills/sync-docs-and-ci/SKILL.md).

- Keep Python scripts (`generate_code_map.py`, `check_doc_parity.py`) stdlib-only and Python 3.9+ compatible (`from __future__ import annotations`).
- Keep shell scripts (`run_checks.sh`, `setup.sh`, `.githooks/*`) macOS bash 3.2 compatible (`set -euo pipefail`, no `mapfile`/`declare -A`).
- Never silently skip failing checks: honor `--strict` and exit non-zero when configured checks, imports, or files are missing.
- Never write logs, caches, or repo state when importing target modules for contract inspection (mock side effects first).
- When adding or renaming a check here, update `.githooks/pre-commit`, `.githooks/pre-push`, and `.github/workflows/ci.yml` in the same turn.
