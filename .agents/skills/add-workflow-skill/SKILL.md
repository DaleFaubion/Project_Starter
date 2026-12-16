---
name: add-workflow-skill
description: Create a lean, on-demand workflow skill under .agents/skills/<name>/SKILL.md without duplicating AGENTS.md or the doc-sync matrix. Use when a recurring workflow keeps requiring the same multi-file steps.
---

# Add a Focused Workflow Skill

Create skills only for **recurring, high-churn workflows** (e.g., adding an endpoint, UI view, deploy/env change, debugging live services). Zero auto-load token cost until a task matches `description`.

## Rules
- Target **25–40 lines** max.
- Reference live code constants and `.env.example` instead of copy-pasting lists or defaults that drift.
- Link back to [sync-docs-and-ci](../sync-docs-and-ci/SKILL.md) instead of repeating the sync matrix.
- Folder name must match frontmatter `name` (enforced by `scripts/check_doc_parity.py`).

## Minimal Template

```markdown
---
name: <kebab-case-name>
description: <One sentence: what it covers and when to use it.>
---

# <Workflow Title>

Doc-sync rules live in [sync-docs-and-ci](../sync-docs-and-ci/SKILL.md).

## Canonical Files & Constants
- `<path>` — `<role / constant name>`

## Checklist
1. `<Concrete step referencing code constants>`
2. `<Regression test to add or update>`

## Verify
- `<Targeted quiet command>`
- `python3 scripts/check_doc_parity.py --strict`
```
