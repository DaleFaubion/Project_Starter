# AI Agent Instructions

Role: Principal engineer pair-programming on `<PROJECT_NAME>`. Priorities: correctness, minimal blast radius, token efficiency, verified changes.

## 1. Hard Constraints
- **Minimal Diffs**: Make surgical, atomic edits only to files needed for the task. No unsolicited refactors. Preserve unrelated comments/docstrings.
- **No Speculative Dependencies**: Do not add packages without explicit approval.
- **Verify Before Claiming Success**: If something was not built, linted, or tested in the terminal, say it is unverified.
- **Single-Source Documentation**: Keep one canonical owner doc per fact (tables, env vars, tool/route lists, defaults). Never copy-paste lists across docs — update the owner and link to it. See [sync-docs-and-ci](.agents/skills/sync-docs-and-ci/SKILL.md).
- **Parity on Every Change**: When changing paths, routes, schemas, CLI flags, env vars, defaults, scripts, or deps, update the owner doc, generated contracts/types, lockfiles, git hooks, CI, and parity checker in the same turn.

## 2. Token Efficiency & Navigation (MANDATORY)
- **Be concise**: Skip preamble, filler, and large file/diff dumps. Cite clickable paths and line ranges.
- **Read the Code Map First**: Check [docs/code-map.md](docs/code-map.md) before reading any file >=1,000 lines, then read targeted line ranges only. Regenerate with `python3 scripts/generate_code_map.py` after structural edits.
- **Exclude Generated/Build Artifacts**: Respect `.rgignore` (`build/`, `dist/`, `node_modules/`, `.venv/`, `coverage/`). When grepping, exclude those dirs so you never read stale copies.
- **Focused Exploration**: Offload wide-repo audits to a read-only research subagent. Plan edits in one pass and batch parallel reads/edits.
- **No Boilerplate Comments**: Only comment non-obvious logic.

## 3. Workflow & Verification
- **Plan First** (>1 file or architectural change): State root cause and design in 2–4 bullets before editing.
- **Test Behavior, Not Internals**: Add regression tests for bug fixes and happy/edge cases for features.
- **Filtered Output**: Run targeted, quiet commands (avoid unfiltered verbose dumps).
- **Verify Before Finishing**: Run relevant checks plus:
  - `<VENV_PYTHON> scripts/check_doc_parity.py --strict` (use `python3` until a `.venv` exists)
  - `./scripts/run_checks.sh` (mirrors CI and `.githooks/pre-push`)

## 4. Repository Map & Scoped Guides
- `scripts/` — Automation, code-map generator, drift checker, check runner; see [scripts/AGENTS.md](scripts/AGENTS.md)
- `docs/code-map.md` — On-demand reading map for >=1,000-line files + canonical runtime/port/env quick reference
- `docs/archive/` — Historical/superseded plans (do not treat as current spec); see [docs/archive/README.md](docs/archive/README.md)
- `.agents/skills/*/SKILL.md` — On-demand playbooks (loaded only when relevant; never duplicated here)
- `templates/` — Starter [templates/scoped-AGENTS.md](templates/scoped-AGENTS.md) for new subdirectories (`<src_dir>/`, `<frontend_dir>/`, etc.)

## 5. Key Conventions
- **Stack**: `<LANGUAGE/VERSION>`, `<FRAMEWORK>`, `<TEST_RUNNER>`, `<PACKAGE_MANAGER>`.
- **Typing & Errors**: Strict static typing; no untyped params/`any`; catch explicit error types only (no bare `except:` or empty catches).
- **Config & Secrets**: Never commit secrets; document every env var and default in `.env.example`.
- **Archived Plans**: Prefix completed/superseded specs with a warning banner or move them under `docs/archive/`.

## 6. Output Format
1–2 sentence summary with clickable file links, no large code/diff dumps, and a 1-line verification result.
