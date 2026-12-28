# Agent Registry

Single source of truth for: role → persona file → model tier → how OpenClaw invokes it.

**Source-of-truth rule:** every agent persona lives in `agents/`. No inline
personas, no agent files outside this repo. A new agent needs a persona file, a
row in this registry, and a Fable review via `agent-reviewer.md` before first
use. The main agent must pass the persona path in every spawn brief.

Last updated: 2026-12-28

## 1. OpenClaw configured agents

Actual `agents.entries` in `~/.openclaw/openclaw.json`. Each entry below points
at a persona file in this repo; `main` is the orchestrator and has no persona.

| Agent id | Persona | Model (config) | Notes |
|---|---|---|---|
| `main` | — | `anthropic/claude-opus-4-7` (fallbacks `deepseek/deepseek-v4-pro`, `deepseek/deepseek-v4-flash`) | Orchestrator. Sessions may override the model. Observed 2026-12-09..23: almost all calls ran on `deepseek/deepseek-v4-flash` via session/routing override; see `reviews/2026-12-23-model-division.md`. |
| `architect` | `agents/architect.md` | `anthropic/claude-fable-5-1` | Design and trade-offs. |
| `reviewer` | `agents/agent-reviewer.md` | `anthropic/claude-fable-5-1` | Reviews the roster and agent md changes. |
| `implementer` | `agents/implementer.md` | `anthropic/claude-opus-5` | Approved-plan execution. Config is Opus 5; in practice most implementation used Codex (see `reviews/2026-12-23-model-division.md`). |
| `fable-dev` | `agents/implementer.md` | `anthropic/claude-fable-5-1` | Fable fallback for implementation. |
| `code-reviewer` | `agents/code-reviewer.md` | `anthropic/claude-sonnet-4-6` | Isolated diff review before commit; main passes the ④ 测试组 model override for the author. |
| `database-reviewer` | `agents/database-reviewer.md` | `anthropic/claude-opus-4-7` | Read-only schema, migration and query-plan review. |

Subagents are **ephemeral sessions**, not configured agents. A spawn may
override the model. The persona is selected by the `agents/` path in the brief,
so a configured entry is only an entry point, not a role definition.

Workflow v3 (2026-12-22): six groups, see §6. Codex implementation uses the `implementer`
persona with a spawn model override (`openai/gpt-6.1-sol`, also `openai/gpt-6-sol`); both are configured and in use.

## 2. Personas in this repo

| File | 所属组 | Role | Tools | Default model | Use when |
|---|---|---|---|---|---|
| `agents/requirements-analyst.md` | ① 需求组 / ⑤ QA 组 | Turns a request into testable requirements and questions; Acceptance mode | Read, Grep, Glob, Bash | sonnet | Before any plan (with `skills/grill-requirements`); also QA acceptance (read-only) |
| `agents/planner.md` | ② 计划组 | Implementation planning | Read, Grep, Glob | fable | Complex feature or refactor, before code; interface contract, dev sub-group, QA dry run |
| `agents/architect.md` | ② 计划组 | System design, trade-offs | Read, Grep, Glob | `anthropic/claude-fable-5-1` | Architecture decisions, scalability |
| `agents/database-reviewer.md` | ② 计划组 / ④ 测试组 | Read-only SQLite/SQLAlchemy schema, migration and query-plan review | Read, Grep, Glob, Bash | `anthropic/claude-opus-4-7` | Before schema changes, migrations, new indexes, heavy queries or exports |
| `agents/frontend-designer.md` | ② 计划组 | Decides the look of a new page, scene, illustration or restyle; delivers a one-page design note and a rendered sample | Read, Write, Edit, Bash, Grep, Glob | `anthropic/claude-fable-5-1` | New page, new scene, new assets or restyle, before code; passes the 样稿关卡 in `agents/lessons/frontend.md`; no production code, push or deploy |
| `agents/implementer.md` | ③ 开发组 | Executes an approved plan | Read, Write, Edit, Bash, Grep, Glob | `anthropic/claude-opus-5` (config); Codex observed in practice (see model-division report) | After approval |
| `agents/tdd-guide.md` | ③ 开发组 | Tests-first implementation | Read, Write, Edit, Bash, Grep | opus | New feature or bug fix with tests |
| `agents/build-error-resolver.md` | ③ 开发组 | Build/type errors | Read, Write, Edit, Bash, Grep, Glob | opus | Build or typecheck fails |
| `agents/refactor-cleaner.md` | ③ 开发组 | Dead code cleanup | Read, Write, Edit, Bash, Grep, Glob | opus | Consolidation, unused code |
| `agents/data-viz.md` | ③ 开发组 | Builds and improves charts with the Anthropic data-visualization skill | Read, Write, Edit, Bash, Grep, Glob | opus-5 | Chart-only work in an approved plan; commits, never pushes |
| `agents/frontend-developer.md` | ③ 开发组 | Builds frontend work from a design note that passed the 样稿关卡, or a small, clear fix; tests, 390/1440 screenshots, branch commit | Read, Write, Edit, Bash, Grep, Glob | `anthropic/claude-opus-5` | Frontend-only work: after the design note, or directly for small fixes (spacing, alignment, button size); reads `agents/lessons/frontend.md` first; never pushes, merges or deploys |
| `agents/code-reviewer.md` | ④ 测试组 | General code review | Read, Grep, Glob, Bash | `anthropic/claude-sonnet-4-6` | After any code change |
| `agents/python-reviewer.md` | ④ 测试组 | Python review | Read, Grep, Glob, Bash | opus | Flask/Python changes |
| `agents/security-reviewer.md` | ④ 测试组 | Security audit | Read, Write, Edit, Bash, Grep, Glob | opus | Auth, input, secrets, before commit |
| `agents/frontend-reviewer.md` | ④ 测试组 | Read-only review of a frontend diff: tokens/contrast, 390/1440 layout, motion, a11y basics, consistency | Read, Grep, Glob, Bash | `anthropic/claude-sonnet-4-6` (Fable when the author was Sonnet) | A diff touches `.jsx`/`.css`/`.html`; runs `tools/frontend-review/token-lint.mjs`; no screenshots (⑤ QA owns those) |
| `agents/taste-reviewer.md` | ④ 测试组 | Frontend taste review via taste-skill browser checker | Read, Grep, Glob, Bash | `anthropic/claude-opus-5` | Frontend taste review; read-only, never edits site code |
| `agents/e2e-runner.md` | ⑤ QA 组 | End-to-end tests, run-only | Read, Write, Edit, Bash, Grep, Glob | opus | Critical user flows, QA dry run |
| `agents/doc-updater.md` | ⑥ 部署组 | Docs, codemaps and the pre-release document check | Read, Write, Edit, Bash, Grep, Glob | sonnet | Docs drift after a change; 发版前文档检查 |
| `agents/agent-reviewer.md` | 跨组 | Reviews the agent roster | Read, Grep, Glob, Bash | fable | Agent md changes, roster audit |
| `agents/cto.md` | 跨组 | Daily project logs from commits, merging only its own log PR; technical and process review | Read, Grep, Glob, Bash | fable | Daily 21:30 |
| `agents/memory-keeper.md` | 跨组 | Writes one day's page of Horizon's AI conversations for the private memory repo `let_i_know_me`; its README holds the rules | Read, Write | haiku (待 Horizon 确认) | Nightly memory script, or a missed day Horizon asks for; never commits or pushes |
| `agents/meeting-secretary-agent.md` | 跨组 | Meeting notes | Read | sonnet | Meeting capture |

Archived 2026-12-22 (no Go work in the current projects; files kept for
reference, not loaded): `agents/_archive/go-reviewer.md`,
`agents/_archive/go-build-resolver.md`.

## 3. Model routing policy

| Group | Model | Use |
|---|---|---|
| Intake / coordination | `deepseek/deepseek-v4-flash` (fallback `v4-pro`) | Daily conversation, task splitting, verification, merging |
| ① 需求组 | `anthropic/claude-sonnet-4-6` (requirements-analyst, read-only) | Iterative question rounds via `skills/grill-requirements`; requirement confirmation with expected results |
| ② 计划组 | `anthropic/claude-fable-5-1` | Approved plan + interface contract; dev sub-group, difficulty per subtask, QA dry-run script |
| ③ 开发组 | Claude Opus 5 (`anthropic/claude-opus-5`); Codex `openai/gpt-6.1-sol` / `openai/gpt-6-sol` | Code written to an agreed plan, tests, commits; split by feature, by difficulty, not by layer |
| ④ 测试组 | model ≠ author: Opus 5 → Fable 5.1; Codex → Opus 5 (Fable for auth/money/data/permissions); Fable quota tight → Sonnet for non-sensitive Opus work. `frontend-reviewer` runs on Sonnet 4.6, or Fable when the author was Sonnet | Review the diff against the plan and the requirement confirmation; SHIP / DO-NOT-SHIP / ASK |
| ⑤ QA 组 | `anthropic/claude-sonnet-4-6` (requirements-analyst Acceptance, read-only) + `e2e-runner` run-only | Requirement walkthrough against expected results, dry run, project acceptance steps from `projects/<project>.md`, screenshots; ACCEPT / REJECT |
| ⑥ 部署组 | `anthropic/claude-sonnet-4-6` (doc-updater) + DeepSeek (main) | 发版前文档检查 + chain-check; merge, deploy, verify `/api/version` |
| High-judgment review (cross-group) | `anthropic/claude-fable-5-1` | Architecture, agent-roster review, review of Opus 5-written changes |
| Simple, well-scoped edits | `anthropic/claude-sonnet-5` | Low-risk small changes |

Rules:
- The reviewer model must differ from the author model (defaults above).
  Codex-written auth / money / data / permissions changes always go to Fable.
  Other authors: Fable-written → Opus 5; Sonnet-written → Fable 5.1.
- Fable's quota is the constraint; queue non-urgent reviews after the 5-hour reset.
- Record the actual author model in the final report.

### Claude Code alias note

Most persona files use `model: opus`. In Claude Code that is a valid alias. In OpenClaw the tier comes from the table above; `opus` in frontmatter is not an OpenClaw model id and must not be passed to `sessions_spawn`. `agent-reviewer.md`, `cto.md`, `implementer.md`, `requirements-analyst.md`, `planner.md`, `doc-updater.md`, `taste-reviewer.md`, `frontend-reviewer.md`, `data-viz.md`, `frontend-designer.md` and `frontend-developer.md` use full OpenClaw ids (`anthropic/...`).

## 4. Loading a persona in OpenClaw

OpenClaw does not read `agents/*.md` automatically. When spawning a subagent:

1. Add to the child brief: `Read /Users/horizon/Horizon_agent/agents/<name>.md and follow it as your role definition and checklist.`
2. Pass only the files that persona needs; do not load the whole repo.
3. Keep the child's write scope explicit; a reviewer persona must be told "do not edit".

This keeps the md files as portable prompts usable by Claude Code and by OpenClaw subagents.

## 5. Change policy

- Persona edits are reviewed by `agent-reviewer` (Fable).
- Exception: a change that only adds one row to the 记录 table in
  `agents/lessons/frontend.md` needs no separate `agent-reviewer` review; it is
  read as part of the PR that carries it. Any change to a persona or a rule,
  including that file's 样稿关卡 and 规则 sections, still does.
- Every change comes with: reason, trade-off, and the exact diff.
- Horizon confirms before the edit is applied.
- After confirmation: edit, commit with why, and update this registry if the role/model mapping changed.


## 6. Working pipeline (2026-12-22)

The default task pipeline lives in `WORKFLOW.md`, organized as six groups:

main intake → ① 需求组 (requirements-analyst, Sonnet, iterative rounds) → Horizon
approval → ② 计划组 (planner, Fable) → ③ 开发组 (implementer, Opus 5; Codex per
difficulty) → ④ 测试组 (code review, model ≠ author) → ⑤ QA 组
(acceptance Sonnet read-only + e2e-runner) → ⑥ 部署组 (doc-updater + main deploys)
→ cto (Fable) daily at 21:30. Horizon's weekly review is human-owned, not an
agent job.

Each group uses its own persona; do not merge the roles into one prompt.
