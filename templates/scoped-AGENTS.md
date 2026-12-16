# `<SUBDIR_NAME>` Guidelines

Global rules live in [AGENTS.md](../AGENTS.md); doc-sync matrix lives in [sync-docs-and-ci](../.agents/skills/sync-docs-and-ci/SKILL.md).

- **Purpose**: `<1-line summary of what lives in this directory and what does not>`.
- **Boundaries**: `<Allowed imports / layer constraints — e.g., never import presentation from core>`.
- **Key Invariants**:
  - `<Invariant 1 — reference the canonical code constant, do not copy-paste lists>`
  - `<Invariant 2 — e.g., auth fail-closed behavior, timeout/resource cleanup>`
- **Local Verification**: `<Targeted quiet test/lint command for this directory>`.
