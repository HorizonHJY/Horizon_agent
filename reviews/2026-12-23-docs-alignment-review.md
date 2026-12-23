# 2026-12-23 — Horizon_agent docs alignment review

- Reviewer: Fable 5.1 (`agent-reviewer`, read-only)
- Scope: PR #16 commits `923f765`, `8dc902d`, `6f34eb8`, plus the v2 additions
- Verdict: **APPROVE WITH CHANGES**; P1/P2 findings below were fixed in `6f34eb8` and later commits.

## P1 findings (fixed)

1. `agents/REGISTRY.md` §1 reported `main` as unset; the gateway config and live sessions use `anthropic/claude-opus-4-7` with DeepSeek fallbacks. Restored the config values and recorded the observed runtime use separately.
2. `agents/cto.md` backflow step allowed closing duplicates and merging PRs. Re-scoped to read-only issue triage: comment duplicates, open a branch PR as a proposal, never commit main or merge.

## P2 findings (fixed or recorded)

- Removed stale Codex-unavailable wording and old model ids from WORKFLOW, REGISTRY, AI_TEAM, planner, and a workflow skill.
- `reviews/usage/2026-12.md` and `AI_TEAM.md` were cleaned of account names and cost details.
- Planner text now assigns saving `Doc/plans/<date>-<topic>.md` to main.
- `CLAUDE.md` lists the retained directories and points to README.
- 390/1440-specific acceptance now points to `projects/<project>.md`.
- `reviews/2026-12-23-project-rule-map.md` was abstracted after review.

## Note

`code-reviewer.md` frontmatter uses `anthropic/claude-sonnet-4-6`; the dashboard only displays frontmatter model; no routing code reads that line. Reviewer remains the main-spawned model override described in REGISTRY.
