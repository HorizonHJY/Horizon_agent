# 2026-12-23 — Horizon_agent dashboard tabs review

- Author: Opus 5 (`anthropic/claude-opus-5`), commit `160b84f`
- Reviewer: Fable 5.1 (`anthropic/claude-fable-5-1`), read-only
- Verdict: **SHIP** (no P1; P2s logged below)

## Verified

- `python3 dashboard/test_serve.py`: 28 tests pass.
- `/api/skills/<id>` path/id probes all 404; installed skills 403 without content; detail redaction applied; index has no filesystem paths.
- `skills/installed.json`: 62 entries match the 62 mirrored skills.
- 390/1440 layout: no page overflow, tabs one row, no console errors; malformed hash falls back to Overview.
- Interaction smoke: tab click, relation chip jump, category toggle, skill intro/detail, reload restore, installed no-detail.

## P2 (recorded, not blocking)

- `dashboard/serve.py:267,277` — a non-string `name:` value in a SKILL.md frontmatter can crash `.lower()` in sorting and turn `/api/skills` into 500. Coerce to `str()` or fall back to directory name.
- `dashboard/index.html:1034,1041` — 30s refresh re-renders skill/relations DOM, which can drop focus/scroll in an open SKILL.md detail. Skip when payload unchanged or re-render only on first/manual refresh.
- `dashboard/serve.py:244,300` — installed manifest is read twice per request; skill index rescans all 122 files per detail request (small today, optimization only).
- `dashboard/serve.py:360+` — error bodies lack stable `code` fields (same shape as existing definitions route).
- Plan sorting says configured-first, implementation sorts bound-first; align plan or sort.
- `hash` category values are not validated/encoded before write-back.
- Persona `skills:` frontmatter edits require Horizon confirmation before merge.

## Screenshots

`Doc/shots/2026-12-23-dashboard-tabs/` (kept local, not committed because live labels can include private project data).
