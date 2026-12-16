# Project Starter Guide

How to use this starter for every new project, retrofit existing repos, prevent both documentation drift **and** codebase bloat, and keep AI agent token usage tight.

---

## 1. Core Principles

1. **Separate always-loaded vs. on-demand context**: Keep `AGENTS.md` tiny (invariants + links, enforced by line budget). Put deep procedures in `.agents/skills/*/SKILL.md` and symbol line ranges in `docs/code-map.md`.
2. **Generate what drifts**: Line maps, API specs, and client types should be script-generated and `--check` verified — never hand-maintained.
3. **Fail loudly, never silently skip**: Run parity checks with the project venv Python and `--strict` in CI and git hooks. Mock import-time side effects (log files, DB connections, background threads) before importing app modules.
4. **One owner per fact**: Copy-pasted tables, env defaults, and route/tool lists are the #1 cause of drift. Keep one canonical owner doc and link to it.
5. **Guidance + enforcement**: `AGENTS.md` and skills are *guidance*; CI, hooks, linters, and contract tests are *enforcement*. Agents and humans occasionally skip prose — they cannot merge past a failing check.

---

## 2. How to Roll This Out to Other Projects

### Option A — New project from this folder (fastest for local starts)
```bash
cp -R /path/to/Project_Starter /path/to/new-project
cd /path/to/new-project
git init
./setup.sh
./scripts/run_checks.sh --doctor
```
Git never auto-enables `.githooks/` on clone — `./setup.sh` sets `git config core.hooksPath .githooks` and ensures hook/script executable bits. Mirror the exact same checks in `.github/workflows/ci.yml` so checks still run if someone skips local hooks.

### Option B — GitHub Template Repository (best for multiple repos)
Push this folder to a private or public GitHub repo, enable **Settings → Template repository**, and click **Use this template** whenever starting a new project. Remind contributors in `README.md` to run `./setup.sh` after cloning.

### Option C — Existing repo (use the Bootstrap Prompt below)
Open the existing repo in Antigravity (or any coding agent) and paste the **Bootstrap Prompt** in [Section 4](#4-bootstrap-prompt-for-existing-repos).

### Option D — Global Antigravity reuse
- Use `/learn` to persist your preferred working rules across conversations.
- Or ask Antigravity to package this starter skeleton as a global skill under `~/.gemini/antigravity/skills/` so you can say *"apply my project-starter setup"* in any new or existing repo.

---

## 3. Customization Checklist (New Project)

After copying this starter:

1. **Replace placeholders** (`<PROJECT_NAME>`, `<LANGUAGE/VERSION>`, `<FRAMEWORK>`, `<TEST_RUNNER>`, `<PACKAGE_MANAGER>`) in `AGENTS.md`, `README.md`, and `.env.example`.
2. **Update `docs/code-map.md` Quick Reference** with real ports, entrypoints, runtime modes, auth boundaries, and any skip-list notes (e.g., standalone demo/fixture files agents should ignore).
3. **Update `# === PROJECT CONFIG ===` in `scripts/check_doc_parity.py`**:
   - Add your live source dirs (`src/`, `backend/`, `frontend/`, etc.) to `DOC_PATH_PREFIXES`.
   - Set `ENV_OWNER_DOC` if a canonical doc repeats `.env.example` keys.
   - Add API schema / typegen diffs to `CONTRACT_CHECKS` (OpenAPI, GraphQL, protobuf, `openapi-typescript`).
   - Register runtime-only files (e.g., `logs/app.log`, `.env`) in `IGNORED_BACKTICK_PATHS` only when prose legitimately references them.
   - Add project-specific rules inside `run_custom_invariants()` (tool/route/profile counts, reverse registration checks).
4. **Add scoped guides** only where subsystems need distinct invariants: copy `templates/scoped-AGENTS.md` into `<subdir>/AGENTS.md` and keep it `<=25` lines.
5. **Uncomment stack commands** (lint, strict types, tests, dead-code, duplication) in `.githooks/pre-commit`, `scripts/run_checks.sh`, and `.github/workflows/ci.yml` together so `PARITY_TARGETS` stays aligned.
6. **Add domain workflow skills** under `.agents/skills/` using `.agents/skills/add-workflow-skill/SKILL.md` for recurring high-churn tasks (e.g., adding an endpoint, deploy/env changes, debugging live services).
7. **Remove or archive this file** once set up if you don't want starter instructions sitting in your product repo (update links in `README.md`, `ROOT_FILES_TO_CHECK` in `scripts/check_doc_parity.py`, and `./scripts/run_checks.sh`).

---

## 4. Bootstrap Prompt for Existing Repos

Paste this into an agent session opened inside an existing repository:

```text
Set up token-efficient, drift-resistant documentation and automated parity checks for this repository. Inspect the repo first (read-only), propose a brief plan, and then implement:

1. Lean Root & Scoped AGENTS.md:
   - Keep root AGENTS.md under ~60 lines and each scoped <subdir>/AGENTS.md under ~25 lines.
   - Store each fact in ONE canonical owner file; replace duplicated tables, env lists, and workflow prose with 1-line links.
   - Include rules for minimal diffs, targeted line-range reads via the code map, excluding stale/build artifacts, strict verification, and same-turn doc sync.

2. On-Demand Code Reading Map (scripts/generate_code_map.py -> docs/code-map.md):
   - Scan live source files >=1,000 lines (skipping build/vendor/lock/generated files).
   - Extract classes/methods/functions (AST for Python, regex/symbols for other languages) and section banners with line ranges.
   - Include a compact static Quick Reference table for ports, runtime modes, entrypoints, and auth boundaries, preserved between marker comments.
   - Support --check to fail when docs/code-map.md is stale, and keep the generator compatible with both system Python and the project venv.

3. Search Hygiene (.rgignore):
   - Exclude generated, build, venv, cache, and test-artifact directories (build/, dist/, node_modules/, .venv/, coverage/) so searches never hit stale duplicate files.

4. Progressive-Disclosure Skills (.agents/skills/*/SKILL.md):
   - Create a single sync-docs-and-ci skill holding the canonical Documentation Sync Matrix (what changed -> which single owner doc/schema/lockfile/hook to update).
   - Create focused skills ONLY for recurring high-churn workflows in this repo (25-40 lines each), referencing code constants instead of hardcoding duplicated lists and linking back to sync-docs-and-ci.

5. Automated Drift Checker (scripts/check_doc_parity.py) & Hooks:
   - Check local markdown links AND heading anchors across all live docs, skills, architecture docs, and PR template.
   - Check concrete backticked repo file paths in live docs (excluding clearly marked archived/planned docs and runtime-only files) to catch renamed/deleted files.
   - Verify generated docs/code-map.md --check.
   - Verify repo-specific invariants (registered tools/routes/profiles/env vars documented in their single canonical owner doc with matching counts and defaults).
   - Verify generated API contracts/types match live schemas without side effects (stub log/DB/thread init on import), diffing HTTP methods and schemas (not just path keys), and support --strict so missing venvs or tools fail loudly instead of silently skipping.
   - Verify target parity across CI config, local check runner, and git hooks (.githooks/pre-commit, .githooks/pre-push).
   - Add a concise check in .github/pull_request_template.md reminding contributors to regenerate the code map, contracts, and run parity checks.

6. Audit & Archive Existing Docs:
   - Fix any factual drift (wrong ports, paths, CLI flags, env defaults, test counts, dead references).
   - Add a clear historical banner (<!-- doc-parity: archived -->) or move to docs/archive/ on completed/superseded plan docs and replace giant completed checklists with a compact status table + still-open items.

Verify by running the code-map generator, strict parity checker, linter/typechecker on all new scripts, shell syntax checks on hooks/scripts, and reporting the before/after line & byte count of all auto-loaded AGENTS.md files.
```

---

## 5. What These Files Prevent vs. What Needs Code Gates

Documentation + `scripts/check_doc_parity.py` solve **only half** of keeping a codebase tight and unredundant. Pair them with automated code-health gates in CI and `scripts/run_checks.sh`.

| Docs + `check_doc_parity.py` Prevent | They Do NOT Prevent (Need Code Gates) |
| --- | --- |
| Stale READMEs, wrong ports/env defaults, broken links/anchors | Copy-pasted logic across two modules |
| Agents reading 4,000-line files blindly | Files silently growing to 4,000 lines in the first place |
| Schema/type mismatches (e.g., `openapi.json` vs `api.d.ts`) | Unused functions, stale feature flags, orphan helpers |
| Missing/contradictory workflow guidance & hook/CI drift | Circular imports and tangled module boundaries |

---

## 6. The 4 Recommended Code-Health Gates

Wire these into `.github/workflows/ci.yml` and `scripts/run_checks.sh` (see the commented job templates in `.github/workflows/ci.yml`):

| Gate | Python | JS / TS | Go | Rust |
| --- | --- | --- | --- | --- |
| **1. Dead code & orphans** | `vulture` | `knip` | `golangci-lint` (`unused`) | `cargo clippy` |
| **2. Duplication & complexity** | `jscpd` + Ruff `C901` / line limits (~500–800L) | `jscpd` + ESLint `max-lines` / `complexity` | `jscpd` + `gocyclo` | `jscpd` + Clippy cognitive complexity |
| **3. Architecture / import boundaries** | `import-linter` (`lint-imports`) | `madge --circular` | `depguard` | workspace crate boundaries |
| **4. Strict types, formatting & tests** | `mypy --strict`, `ruff`, `pytest -q` | `tsc --strict`, formatter, test runner | `go vet`, `gofmt`, `go test` | `cargo fmt --check`, `cargo test` |

Plus run a periodic read-only cross-module audit using [.agents/skills/audit-repo-drift/SKILL.md](.agents/skills/audit-repo-drift/SKILL.md) to catch semantic drift single-file edits miss (unused env exports, dead bridge/router phrases, misleading security prose).

---

## 7. Implementation Lessons Baked Into This Starter

- **No silent `ImportError` skips**: Always invoke `scripts/check_doc_parity.py --strict` with the project venv Python (`.venv/bin/python` when present).
- **No import-time side effects**: When extending `scripts/check_doc_parity.py` to import an app for live schema inspection, patch logger/file/DB/thread setup first so read-only environments never crash with `PermissionError`.
- **Inspect ASTs thoroughly**: When parsing Python registries with `ast`, check both `ast.Assign` and `ast.AnnAssign`, plus indirect subclasses.
- **Check both directions**: Don't just assert code registries appear in docs — reverse-check that every profile/plugin file on disk is registered in code.
- **Guard auto-loaded context size**: `scripts/check_doc_parity.py` enforces `ROOT_AGENTS_MAX_LINES = 65` and `SCOPED_AGENTS_MAX_LINES = 25` so instructions never bloat back up over time.
- **Protect shell portability**: All scripts/hooks stick to macOS bash 3.2 syntax (`set -euo pipefail`, no `mapfile`/`declare -A`), and all Python helper scripts stick to stdlib-only Python 3.9+ so they run everywhere before dependencies are installed.
