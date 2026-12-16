---
name: sync-docs-and-ci
description: Canonical Documentation & CI Sync Matrix. Use whenever adding or changing routes, tools, CLI flags, env vars, defaults, scripts, dependencies, or large files to update the single owner doc, contracts, hooks, and CI in the same turn.
---

# Sync Docs & CI (Canonical Matrix)

This file is the **single owner** of documentation-sync rules. Do not duplicate this table inside `AGENTS.md` or other skills — link here instead.

| What Changed | Update in the Same Turn |
| --- | --- |
| Env var added, renamed, or default changed | `.env.example` (+ `ENV_OWNER_DOC` in `scripts/check_doc_parity.py` if enabled) |
| Port, runtime mode, entrypoint, or auth boundary | `docs/code-map.md` Quick Reference table |
| Structural edit to any `>=1,000`-line source file | Run `python3 scripts/generate_code_map.py` |
| API route, request/response schema, or tool registry | Canonical owner doc + regenerate schema/client types + register in `CONTRACT_CHECKS` in `scripts/check_doc_parity.py` |
| New/renamed script, check, or git hook | `scripts/run_checks.sh`, `.githooks/pre-commit` / `.githooks/pre-push`, `.github/workflows/ci.yml`, and `PARITY_TARGETS` + `EXECUTABLE_FILES` in `scripts/check_doc_parity.py` |
| New source directory (e.g., `src/`, `backend/`, `frontend/`) | Add prefix to `DOC_PATH_PREFIXES` in `scripts/check_doc_parity.py` and optionally copy `templates/scoped-AGENTS.md` (`<=25` lines) |
| Completed or superseded plan/RFC | Move to `docs/archive/` or add `<!-- doc-parity: archived -->` banner (see `docs/archive/README.md`) |
| Dependency added or upgraded | Manifest + lockfile + CI setup step (only after user approval) |
| New recurring multi-file workflow | Add a focused skill via `.agents/skills/add-workflow-skill/SKILL.md` |

## Verification Gate

Run before finishing any change above (prefer `.venv/bin/python` when a venv exists):

```bash
python3 scripts/generate_code_map.py --check
python3 scripts/check_doc_parity.py --strict
./scripts/run_checks.sh
```
