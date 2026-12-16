---
name: audit-repo-drift
description: Perform a read-only audit across docs, skills, env templates, hooks, CI, and large source files to catch documentation drift, dead exports, stale references, and context bloat. Use periodically or after major refactors.
---

# Periodic Read-Only Repo Drift Audit

Automated checks catch broken links, stale code maps, and hook drift — they do **not** catch cross-module semantic drift (e.g., unused env exports, dead registry phrases, misleading security prose). Run this audit read-only before proposing edits.

## What to Check
1. **Docs vs. Code Reality**: Ports, log paths, CLI flags, env defaults, auth/fail-closed behavior, CORS origins, and mocked test routes.
2. **Dead / Unwired Artifacts**: Env vars exported in scripts but never read in source; registry/router strings pointing to deleted handlers; stale build/vendor copies outside `.rgignore`.
3. **Duplication & Context Bloat**: Repeated tables/lists across docs; `AGENTS.md` files drifting above line budgets; new `>=1,000`-line files missing from `docs/code-map.md`.
4. **Historical Plans**: Completed specs lacking an archive banner or still citing deleted files/constants.
5. **Parity Checker Gaps**: Checks silently skipping without `--strict`, missing `CONTRACT_CHECKS`, or missing `DOC_PATH_PREFIXES` for new source dirs.

## Output Format
Report findings grouped by severity (**High / Medium / Low**), citing exact file paths and line numbers, and separate:
- Doc-only drift fixes (safe batch cleanup)
- Code-only follow-ups (dead code, unused exports — confirm before editing)

After applying approved doc fixes, follow [sync-docs-and-ci](../sync-docs-and-ci/SKILL.md) to verify.
