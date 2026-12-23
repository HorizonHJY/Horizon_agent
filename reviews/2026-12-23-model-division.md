# 2026-12-23 — Model division: docs vs actual use

Read-only comparison from the 14-day usage audit (2026-12-09..12-23); no routing was changed.

| Role | Docs/config said | Actual use |
|---|---|---|
| `main` | `anthropic/claude-opus-4-7` + DeepSeek fallbacks | `deepseek/deepseek-v4-flash` 5,055 calls; `claude-opus-4-7` 2 calls |
| `implementer` | `anthropic/claude-opus-5` | Mostly Codex: `openai/gpt-6.1-sol` 3,506 calls, `openai/gpt-6-sol` 133 calls |
| `code-reviewer` | `anthropic/claude-sonnet-4-6` | Claude CLI/Sonnet review calls; small volume |
| `fable-dev` | `anthropic/claude-fable-5-1` | Mostly Claude CLI; 22 calls were override to `deepseek/deepseek-v4-pro` |
| `architect` / `reviewer` | `anthropic/claude-fable-5-1` | Claude CLI |
| `database-reviewer` | `anthropic/claude-opus-4-7` | Opus 4.7; very small volume |

## Codex-written sensitive or boundary-touching changes (from session labels)

- `Codex: iOS PR3 moderation backend` — moderation/permissions; reviewer required separately.
- `Codex: group invite friends` / `Codex: group invite deep link` — invitations and membership.
- `Codex: board anonymous` — anonymous content/privacy boundary.
- `Codex: market seen sync` — read-state tracking.
- `Codex: implement UTC time fix` — date/time display used across listings.

These were implementation sessions; this report does not change routing. Review records and any P1/P2 follow-ups stay in the project/PR history.
