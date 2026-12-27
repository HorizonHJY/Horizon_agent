# CLAUDE.md — Horizon_agent

Horizon_agent is the headquarters for Horizon's agent team. **Read `README.md` first**; it says what to read every time and what to read only when the task needs it. What is where:

- `WORKFLOW.md` — six-group pipeline, review/QA gates, backflow rules and release rules.
- `agents/REGISTRY.md` — the single source of truth for roster, OpenClaw model config (§1), persona map (§2), routing (§3) and change policy (§5).
- `constitution/` — coding, API, logging, dependency and collaboration standards.
- `projects/<project>.md` — acceptance record for each project.
- `rules/` — common and language-specific rules; `rules/common/agents.md` points to REGISTRY.
- `skills/` — skill library (categories under subfolders; pick from `skills/INDEX.md`); synced copies under `~/.claude/skills` and `~/.openclaw/` are not edited directly.
- Other retained directories: `commands/`, `hooks/`, `dashboard/`, `tools/`, `horizon_prompt/`.

The old long framework manual (individual persona listings, Next.js/Supabase/Solana examples and hook catalogue) was removed on 2026-12-23; its still-current general conventions live in `rules/` and `WORKFLOW.md`.
