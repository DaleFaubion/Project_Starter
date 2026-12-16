## Summary

- `<What changed and why (1-3 bullets)>`

## Parity & Documentation Checklist

- [ ] Updated the **single canonical owner doc** for any changed env var, default, route, tool, CLI flag, or port (see `.agents/skills/sync-docs-and-ci/SKILL.md`).
- [ ] Regenerated `docs/code-map.md` (`python3 scripts/generate_code_map.py`) if any `>=1,000`-line file changed structurally.
- [ ] Regenerated API/schema contracts and client types (if applicable).
- [ ] Verified hooks, `scripts/run_checks.sh`, and `.github/workflows/ci.yml` match for any added/renamed check.
- [ ] Passed `python3 scripts/check_doc_parity.py --strict` and `./scripts/run_checks.sh`.

## Testing

- `<Exact commands run and results>`
