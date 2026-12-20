# Agent dashboard — "Horizon agent overview"

A one-file local page that shows the agents as people in an office (who is at a
desk, who is on the sofa), the workflow stage each running agent is in, and
below that the roster, who does what, which tools and models each persona uses,
and what OpenClaw is running right now. Read-only: it renders the repo's files,
it never edits them.

## Run

```sh
cd /Users/horizon/Horizon_agent          # or any checkout / worktree
python3 dashboard/serve.py               # http://127.0.0.1:8899/
python3 dashboard/serve.py --port 9000   # other port
python3 dashboard/serve.py --check       # print /api/agents JSON, no server
python3 dashboard/test_serve.py          # unit checks for the /api/active mapping
```

Python 3.9+ standard library only. No build step, no packages, no auth, binds
127.0.0.1 only. Stop with Ctrl-C.

## Routes

| Route | What |
|---|---|
| `/` | `dashboard/index.html` (vanilla HTML/CSS/JS, auto-refreshes every 30 s) |
| `/api/agents` | Roster JSON parsed from `agents/*.md` frontmatter and `agents/REGISTRY.md` |
| `/api/active` | Current OpenClaw activity from the CLI; `sessions` is the raw list, `runs` maps each session to a configured agent (see below); `{"available": false, ...}` when no CLI works |
| `/healthz` | `{"ok": true}` |

## Sections and their source of truth

| Section | Shows | Source of truth |
|---|---|---|
| Header | live seconds since the last successful refresh, registry `Last updated` date | `agents/REGISTRY.md` |
| Office | **Work area**: one desk per running run of a configured agent (avatar, task label, start time, inferred stage), padded to three desks with empty ones. **Rest area**: every configured agent with no running run sits on the sofa; hover shows their last session. **Persona shelf**: persona-only files in a quiet row, no live state because they are not OpenClaw agents | REGISTRY §1 for the people, `/api/active.runs` for the seats |
| Workflow | the 8 stages Intake → Requirements → Approval → Plan → Implement → Review → Deploy → Daily CTO, with the persona per stage; running agents appear as chips on the stage `/api/active` inferred, a stage with people on it gets a green border; running agents whose stage could not be inferred are listed in a row under the strip, never placed; the note under it is REGISTRY §6 verbatim; **Recent runs** lists `/api/active.runs` (agent, task, started, state, stage; hover state/stage for the basis) | `WORKFLOW.md`, `agents/REGISTRY.md` §6, `/api/active` |
| Configured agents | one card per row of REGISTRY §1: agent id, role, configured model, tools, persona path, status dot | `agents/REGISTRY.md` §1 (ids, models, notes); the bound `agents/<name>.md` frontmatter (tools, description); `/api/active` (status dot) |
| Persona-only agents | `agents/*.md` files that no REGISTRY §1 entry points at; they are loaded by path in a spawn brief | `agents/*.md` frontmatter + REGISTRY §2 role/use-when |
| Model routing | tier → model → use table plus the bullet rules | `agents/REGISTRY.md` §3 |
| Tools by persona | every persona's frontmatter `tools` and `model` next to the registry's role, default model and use-when, so drift between the two is visible | `agents/*.md` frontmatter vs `agents/REGISTRY.md` §2 |
| Live activity | sessions per agent in the last 240 min: status, model, age, tokens, parent session | `openclaw` CLI, see below |

Status dot on a configured card: green = a session for that agent id updated in
the last 10 min or reports running; amber = within 2 h; grey = nothing in the
window; dashed = activity source unavailable.

The pipeline stage labels are the only text in the page not read from a file at
runtime; their owners mirror `WORKFLOW.md` and REGISTRY §6. Everything else is
parsed live on each request, so editing a persona or the registry and reloading
is enough.

## Phone view

Below 600 CSS pixels, the page switches to a single column of configured-agent
cards. Each shows the agent name, the same status dot and text as desktop, last
activity time (local clock), and current running task(s) with inferred stage.
When no run is running, a recent session label is shown when available; idle,
unknown or unavailable activity shows a dash. Long names and tasks wrap without
truncation. The office, workflow, persona lists and tables remain desktop-only;
resize to 600 pixels or wider to see the unchanged full overview. Both views use
the same `/api/agents` and `/api/active` responses and light/dark theme variables.

Auto-refresh remains every 30 seconds, with the existing manual refresh and
checkbox controls. “Last updated: Ns ago” ticks every second and resets only
after both requests return successfully; a failed refresh keeps the previous
successful update age and reports the error. An API response explicitly reporting
activity unavailable still counts as a successful fetch, with unknown status.

## Activity probe

`/api/active` tries, in order, and never fails the page:

1. `openclaw subagents list --json` (not a command in OpenClaw 2026.10.x; the
   negative result is remembered for the process lifetime because the CLI takes
   ~15 s to reject an unknown subcommand).
2. `openclaw sessions --json --all-agents --active 240 --limit 100` (works; ~2 s).
3. Otherwise `{"available": false, "note": ...}`.

Results are cached for 10 s and warmed once at startup. The "Probe details"
disclosure in the page shows which command answered.

## `/api/active.runs` — how sessions become people, states and stages

Each session from the CLI becomes one `runs` entry when it can be tied to a
configured agent id (REGISTRY §1), in this order: `agentId` equals an id; the
session key starts with `agent:<id>:`; the label contains the id as a word.
Anything else goes to `unmapped` and is counted in the page, not shown as a
person. Empty `runs` is a valid answer.

Fields: `agent`, `matched_by`, `key`, `kind`, `label`, `task` (label with a
leading `Name:` prefix stripped; `direct chat` for a direct session with no
label), `state` + `state_basis`, `started_at` (the CLI's `sessionStartedAt`),
`updated_at`, `age_ms`, `stage` (1–8 or null) + `stage_name` + `stage_basis`,
`model`, `parent`, `tokens`.

State, from the CLI's `status`:

| CLI says | state |
|---|---|
| `abortedLastRun` | `aborted` |
| `running` / `active` / `streaming` | `running` |
| `done` / `idle` / `complete…` | `done` |
| no status, updated < 10 min ago | `running` |
| no status, `spawn-child`, updated < 60 min ago | `running` — the CLI reports no status while a child is mid-run and `done` when it ends, but only writes `updatedAt` at turn boundaries, so a child in a long tool loop looks untouched for 20–40 min; the basis string says so |
| no status, older | `unknown` — shown on the sofa with a dashed ring, never at a desk |

Stage, best effort and only when the evidence supports it:

1. Keyword in the session label, first match wins, in this order so that
   "requirements review" lands on 2 and "review the plan" on 6:
   requirement → 2, approv → 3, cto/daily review → 8, deploy/merge/consolidat → 7,
   review/audit → 6, plan/planner → 4, intake/restate → 1,
   implement/build/fix/refactor/migrat → 5 (Chinese equivalents included).
2. Otherwise, the agent's single configured role: `implementer` → 5,
   `code-reviewer` / `database-reviewer` / `reviewer` → 6.
3. Otherwise `null`. `main`, `fable-dev` and `architect` do several kinds of
   work, so they never get a default stage; a label like "dashboard office
   visualization" stays unplaced on purpose.

Known limits: the CLI exposes only the label, not the spawn brief, so a run
whose label does not name its stage stays on the floor; `started_at` for a
long-lived direct session is the session's creation time, so the office shows
"updated … ago" for those instead of "since …".

## Parsing notes

- Frontmatter is the `---` block at the top of each persona: `name`,
  `description`, `tools` (JSON list), `model`. No YAML library; a small subset.
- `REGISTRY.md` is split on `## ` headings; the first markdown table in the
  "configured agents", "personas in this repo" and "model routing" sections is
  read. Backticks are stripped from cells. If a column is renamed the JSON field
  becomes empty rather than the page breaking.
- A persona listed in REGISTRY §2 with no file shows up under `warnings` in
  `/api/agents` and in the page footer.
