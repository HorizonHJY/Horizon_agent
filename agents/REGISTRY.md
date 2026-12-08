# Agent Registry

Single source of truth for: role → persona file → model tier → how OpenClaw invokes it.

Last updated: 2026-12-08

## 1. OpenClaw configured agents

Actual `agents.entries` in `~/.openclaw/openclaw.json`:

| Agent id | Model (config) | Runtime | Notes |
|---|---|---|---|
| `main` | `anthropic/claude-opus-4-7` (primary; fallbacks `deepseek/deepseek-v4-pro`, `deepseek/deepseek-v4-flash`) | `claude-cli` | The only configured agent. Sessions may override the model (this chat currently runs `deepseek/deepseek-v4-flash`). |

Subagents are **ephemeral sessions**, not configured agents. Each spawn can override the model. That is why the team below is a set of persona files plus a routing policy, not fourteen OpenClaw agents.

## 2. Personas in this repo

| File | Role | Tools | Default model | Use when |
|---|---|---|---|---|
| `agents/planner.md` | Implementation planning | Read, Grep, Glob | opus | Complex feature or refactor, before code |
| `agents/architect.md` | System design, trade-offs | Read, Grep, Glob | opus | Architecture decisions, scalability |
| `agents/tdd-guide.md` | Tests-first implementation | Read, Write, Edit, Bash, Grep | opus | New feature or bug fix with tests |
| `agents/code-reviewer.md` | General code review | Read, Grep, Glob, Bash | opus | After any code change |
| `agents/python-reviewer.md` | Python review | Read, Grep, Glob, Bash | opus | Flask/Python changes |
| `agents/security-reviewer.md` | Security audit | Read, Write, Edit, Bash, Grep, Glob | opus | Auth, input, secrets, before commit |
| `agents/database-reviewer.md` | Read-only SQLite/SQLAlchemy schema, migration and query-plan review | Read, Grep, Glob, Bash | opus | Before schema changes, migrations, new indexes, heavy queries or exports |
| `agents/build-error-resolver.md` | Build/type errors | Read, Write, Edit, Bash, Grep, Glob | opus | Build or typecheck fails |
| `agents/e2e-runner.md` | End-to-end tests | Read, Write, Edit, Bash, Grep, Glob | opus | Critical user flows |
| `agents/refactor-cleaner.md` | Dead code cleanup | Read, Write, Edit, Bash, Grep, Glob | opus | Consolidation, unused code |
| `agents/doc-updater.md` | Docs and codemaps | Read, Write, Edit, Bash, Grep, Glob | opus | Docs drift after a change |
| `agents/go-reviewer.md` | Go review | Read, Grep, Glob, Bash | opus | Go changes |
| `agents/go-build-resolver.md` | Go build errors | Read, Write, Edit, Bash, Grep, Glob | opus | Go build/vet fails |
| `agents/meeting-secretary-agent.md` | Meeting notes | Read | sonnet | Meeting capture |
| `agents/agent-reviewer.md` | Reviews the agent roster | Read, Grep, Glob, Bash | fable | Agent md changes, roster audit |
| `agents/requirements-analyst.md` | Turns a request into testable requirements and questions | Read, Grep, Glob | sonnet | Before any plan |
| `agents/implementer.md` | Executes an approved plan | Read, Write, Edit, Bash, Grep, Glob | codex | After approval |
| `agents/cto.md` | Daily technical and process review | Read, Grep, Glob, Bash | fable | Daily 21:30 |

## 3. Model routing policy

| Tier | Model | Use |
|---|---|---|
| Coordination / chat | `deepseek/deepseek-v4-flash` (fallback `v4-pro`) | Daily conversation, task splitting, verification, merging |
| High-judgment review | `anthropic/claude-fable-5-1` | Architecture, code review, agent-roster review |
| Simple, well-scoped edits | `anthropic/claude-sonnet-5` | Low-risk small changes |
| Implementation | Codex (`openai/gpt-5.5` family) | Code written to an agreed plan, tests, commits |

Rules:
- Review and implementation must not be the same model when the change touches auth, money, data, or permissions.
- Fable's quota is the constraint; queue non-urgent reviews after the 5-hour reset.
- Record the actual author model in the final report.

### Claude Code alias note

Most persona files use `model: opus`. In Claude Code that is a valid alias. In OpenClaw the tier comes from the table above; `opus` in frontmatter is not an OpenClaw model id and must not be passed to `sessions_spawn`. Only `agent-reviewer.md` uses a full OpenClaw id (`anthropic/claude-fable-5-1`).

## 4. Loading a persona in OpenClaw

OpenClaw does not read `agents/*.md` automatically. When spawning a subagent:

1. Add to the child brief: `Read /Users/horizon/Horizon_agent/agents/<name>.md and follow it as your role definition and checklist.`
2. Pass only the files that persona needs; do not load the whole repo.
3. Keep the child's write scope explicit; a reviewer persona must be told "do not edit".

This keeps the md files as portable prompts usable by Claude Code and by OpenClaw subagents.

## 5. Change policy

- Persona edits are reviewed by `agent-reviewer` (Fable).
- Every change comes with: reason, trade-off, and the exact diff.
- Horizon confirms before the edit is applied.
- After confirmation: edit, commit with why, and update this registry if the role/model mapping changed.


## 6. Working pipeline (2026-12-06)

The default task pipeline lives in `WORKFLOW.md`:

main intake → requirements-analyst (Sonnet) → Horizon approval → planner
(Sonnet) → implementer (Codex) → code-reviewer (Sonnet) → main deploys →
cto (Fable) daily at 21:30. Horizon's weekly review is human-owned, not an agent job.

Each stage uses its own persona; do not merge the roles into one prompt.
