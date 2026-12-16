# Archived / Historical Documents

Completed implementation plans, superseded RFCs, and one-off migration notes live here so they never pollute live doc parity checks or mislead agents into treating old constants, ports, or paths as current spec.

## Rules
- Move completed/superseded specs into this directory (or prefix in place with the warning banner below).
- Add a brief **Shipped / Still Open** summary at the top if any follow-ups remain; otherwise keep the file as read-only history.
- `scripts/check_doc_parity.py` skips backticked path checks inside `docs/archive/` (except this `README.md`) and inside any markdown file containing `<!-- doc-parity: archived -->`.

## Copy-Paste Historical Banner

```markdown
<!-- doc-parity: archived -->
> [!WARNING]
> **Archived / Historical — `<YYYY-MM-DD>` plan.** Do not treat constants, file paths, or commands below as current spec. Live behavior lives in the canonical docs linked from [README.md](../../README.md) and [docs/code-map.md](../code-map.md).
```
