# `<PROJECT_NAME>`

> **New project from this starter?** Read [STARTER_GUIDE.md](STARTER_GUIDE.md) for setup, the customization checklist, the Bootstrap Prompt (for retrofitting existing repos), and the 4 code-health gates to enable for your stack. Delete or archive `STARTER_GUIDE.md` once customized if you don't want it in your project repo.

`<One-paragraph summary of what this project does and who it is for.>`

## Quick Start

```bash
# 1. Activate git hooks and check prerequisites
./setup.sh

# 2. Configure local environment (never commit .env)
cp .env.example .env

# 3. Run the fast verification suite (doctor mode shows optional tools too)
./scripts/run_checks.sh --doctor
```

## Documentation Map (Single Source of Truth)

| Topic | Canonical Owner |
| --- | --- |
| AI agent rules & constraints | [AGENTS.md](AGENTS.md) |
| Large-file reading map & runtime/port/env quick ref | [docs/code-map.md](docs/code-map.md) |
| Environment variables & defaults | [.env.example](.env.example) |
| Documentation & CI sync matrix | [.agents/skills/sync-docs-and-ci/SKILL.md](.agents/skills/sync-docs-and-ci/SKILL.md) |
| Historical / superseded plans | [docs/archive/README.md](docs/archive/README.md) |
| Starter adoption, gates & retrofit prompt | [STARTER_GUIDE.md](STARTER_GUIDE.md) |

## Repository Layout

- `AGENTS.md` — Lean auto-loaded agent instructions (enforced line budget)
- `.agents/skills/` — On-demand workflow playbooks (`sync-docs-and-ci`, `add-workflow-skill`, `audit-repo-drift`)
- `.githooks/` — Versioned `pre-commit` and `pre-push` hooks (activated via `./setup.sh`)
- `.github/` — PR template and CI workflow mirroring local checks
- `docs/` — Generated `code-map.md` and `archive/` for superseded specs
- `scripts/` — `generate_code_map.py`, `check_doc_parity.py`, and `run_checks.sh` (see [scripts/AGENTS.md](scripts/AGENTS.md))
- `templates/` — Starter [templates/scoped-AGENTS.md](templates/scoped-AGENTS.md) for new subdirectories
- `.env.example` — Canonical environment variable template
- `.rgignore` — Search exclusions so tools skip stale build/vendor/cache files

## Development Commands

| Task | Command |
| --- | --- |
| Activate hooks & verify setup | `./setup.sh` |
| Regenerate code reading map | `python3 scripts/generate_code_map.py` |
| Verify code map freshness | `python3 scripts/generate_code_map.py --check` |
| Verify doc/link/hook/CI parity | `python3 scripts/check_doc_parity.py --strict` |
| Run full fast check suite | `./scripts/run_checks.sh` |
| Environment & optional-tool check | `./scripts/run_checks.sh --doctor` |

## Testing & Verification

Replace `<TEST_COMMAND>`, `<LINT_COMMAND>`, and `<TYPECHECK_COMMAND>` inside `.githooks/pre-commit`, `scripts/run_checks.sh`, and `.github/workflows/ci.yml` once your stack is initialized. Keep all three in sync — `scripts/check_doc_parity.py --strict` verifies required check tokens across them.
