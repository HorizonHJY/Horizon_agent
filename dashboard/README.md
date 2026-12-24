# Agent dashboard — "Horizon agent overview"

A one-file local page with four top tabs: the agents as people in an office plus
the workflow stage each running agent is in; which skills each agent owns; the
skill catalog; and the configuration (roster, who does what, tools and models
per persona, and what OpenClaw is running right now). Read-only: it renders the
repo's files, it never edits them.

## Run

```sh
cd /Users/horizon/Horizon_agent          # or any checkout / worktree
python3 dashboard/serve.py               # http://127.0.0.1:8899/
python3 dashboard/serve.py --port 9000   # other port
python3 dashboard/serve.py --check       # print /api/agents JSON, no server
python3 dashboard/test_serve.py          # API, redaction, metadata and activity unit checks
```

Python 3.9+ standard library only. No build step, no packages, no auth, binds
127.0.0.1 only. Stop with Ctrl-C.

## Routes

| Route | What |
|---|---|
| `/` | `dashboard/index.html` (vanilla HTML/CSS/JS, auto-refreshes every 30 s) |
| `/api/agents` | Roster JSON parsed from `agents/*.md` frontmatter and `agents/REGISTRY.md` |
| `/api/active` | Current OpenClaw activity from the CLI; `sessions` is the raw list, `runs` maps each session to a configured agent (see below); `{"available": false, ...}` when no CLI works |
| `/api/definitions` | `{definitions: [{id, title, group, format, size}], agents: {name: metadata}, mcp_servers: [name], automations: [...]}`; no source paths, commands, payloads or config secrets |
| `/api/definitions/<id>` | Fresh redacted text for a whitelist ID: `{ok, id, title, format, content}`; unknown IDs (including paths) return JSON 404; missing approved files return 503 |
| `/api/skills` | `{generated_at, total, categories: [{id, count, installed}], skills: [{id, name, category, description, installed, has_detail, agents}], agents: [{name, file, configured_as, skills, missing}], unbound: [id], warnings}`; no filesystem paths |
| `/api/skills/<id>` | Fresh redacted `SKILL.md` for one skill: `{ok, id, name, category, format, content}`; unknown IDs (including anything path-shaped) return JSON 404, an installed skill returns 403 with no content, an unreadable file returns 503 |
| `/healthz` | `{"ok": true}` |

## Tabs

| Tab | Hash | Sections |
|---|---|---|
| 1 — 总览 Overview (default) | `#tab=overview` | Office, Workflow (including Recent runs) |
| 2 — Agent · Skill | `#tab=relations` | One card per persona with the skills it owns, plus the unbound-skill group |
| 3 — Skill 目录 | `#tab=catalog` | The three-level skill catalog |
| 4 — 配置 Config | `#tab=config` | Configured agents, Persona-only, 项目说明, MCP 服务, 触发方式, Model routing, Tools by persona, Live activity |

The active tab and the expanded skill live in `location.hash`, so a reload or a
pasted link restores the same view:
`#tab=catalog&cat=design,ops&skill=design__brand&detail=1`. `cat` is the list of
open categories, `skill` the open skill id, `detail=1` its open SKILL.md. An
unknown tab or a malformed skill id falls back to tab 1. The hash is written
with `replaceState`, so tab clicks do not fill the back button, and `hashchange`
re-applies the state. Tabs are a `role="tablist"` with arrow-key, Home and End
navigation.

## Sections and their source of truth

| Section | Shows | Source of truth |
|---|---|---|
| Header | live seconds since the last successful refresh, registry `Last updated` date | `agents/REGISTRY.md` |
| Office | **Work area**: one desk per running run of a configured agent (avatar, task label, start time, inferred stage), padded to three desks with empty ones. **Rest area**: every configured agent with no running run sits on the sofa; hover shows their last session. **Persona shelf**: persona-only files in a quiet row, no live state because they are not OpenClaw agents | REGISTRY §1 for the people, `/api/active.runs` for the seats |
| Agent · Skill | one card per persona: its `skills:` frontmatter resolved to catalog entries (click a skill to jump to tab 3 with it expanded), the configured agent ids bound to that persona, and any `skills:` entry that resolves to no skill folder. The last group lists, by category, every skill no persona's frontmatter names | `agents/*.md` frontmatter `skills:`, `skills/**/SKILL.md`, `agents/REGISTRY.md` §1 |
| Skill 目录 | three levels: category rows collapsed by default with their skill count and installed count → the skill names in that category → the skill's intro (description, category, the agents using it, source) → its `SKILL.md`, fetched when the intro is clicked a second time | `skills/**/SKILL.md` frontmatter, `skills/installed.json` |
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

Below 600 CSS pixels, the tabs become four equal-width buttons and the page
switches to a single column of configured-agent cards. Each shows the agent name, the same status dot and text as desktop, last
activity time (local clock), and current running task(s) with inferred stage.
When no run is running, a recent session label is shown when available; idle,
unknown or unavailable activity shows a dash. Long names and tasks wrap without
truncation. Persona-only agents and the project/MCP/automation sections are also available
on phones, with a near-full-screen scrollable definitions dialog. Every tab
renders at phone width — splitting the page into tabs replaced the old rule that
hid the office, workflow, routing, tools and activity sections below 600 pixels;
the wide tables keep their horizontal scroll container. The Agent · Skill cards
keep their file and skill rows on phones (the roster cards still collapse to the
status summary). Catalog rows stack their intro fields into one column. All
views use the same `/api/agents`, `/api/active` and `/api/skills` responses and
light/dark theme variables.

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


## Read-only agent definitions

Every configured card has a **定义** button, including metadata-only agents with
no persona. Persona-only cards open the same viewer; **项目说明** lists the six
approved project documents. **MCP 服务** exposes names only and includes a
REGISTRY definition button. **触发方式** shows automation names, schedule/time
fields, enabled status and agent ID, never descriptions, commands or payloads.
The dialog uses native focus containment/Escape dismissal, a visible close button,
and a collapsible content area. Markdown is escaped before a minimal renderer
adds headings, bold, inline/fenced code and lists; leading YAML frontmatter
is shown as an escaped preformatted block (no raw HTML or active links).
Other formats use escaped monospace text. There is no edit or save action.

## Skills

`/api/skills` scans `skills/**/SKILL.md` on every request. A skill's id is its
directory path under `skills/` with `/` replaced by `__`
(`design/data-visualization` → `design__data-visualization`); the id is checked
against `^[A-Za-z0-9][A-Za-z0-9_-]*$` and then used as a dictionary key into the
scan. No request string is ever joined to a filesystem path, and no payload
contains one.

Which agent owns which skill comes from one place: the `skills:` list in each
`agents/<name>.md` frontmatter. Entries are directory paths relative to
`skills/`; a leading `skills/` and a trailing `/SKILL.md` are accepted and
normalised. An entry that matches no skill folder is reported per agent in the
page and in `warnings`, and `serve.validate_skill_bindings()` — asserted empty
by `test_serve.py` — fails the test run instead of shipping a dead link.

`skills/installed.json` is the explicit list of third-party skills vendored from
`~/.agents/skills`. Installed skills are listed and show their intro; their
`SKILL.md` is never served (`/api/skills/<id>` answers 403), because the
document belongs upstream and some are large. Nothing is inferred from file
size. A manifest entry matching no skill folder is a validation warning.

`dashboard/definitions.json` is the administrator-owned whitelist: exactly 20
agent Markdown files (including REGISTRY), listed in the `WORKFLOW.md` group
order, and six project documents. IDs are the
only request input used for lookup; request strings never become filesystem
paths. Relative paths resolve from this checkout's repo root. Sibling project
files may therefore be unavailable in an isolated `/tmp` worktree; the list keeps
them visible with `size: null` and the viewer reports unavailability. Absolute
workspace paths are explicitly listed, not expanded from browser input.

Metadata is projected server-side from `/Users/horizon/.openclaw/openclaw.json`:
agent name, model (`primary` for object models), `Persona: <path>` extracted from
the description, workspace, tool allow/deny/profile, and main's subagent allowlist.
Only `mcp.servers` names are returned. Automation data comes from the resolved
`openclaw automations list --json` executable with the existing 20-second timeout;
`nextRunAtMs`/`lastRunAtMs` and state timestamps normalize to `nextRunAt`/`lastRunAt`.
Each source can fail independently with an empty section. The definitions fetch
runs separately so a slow CLI does not block the existing roster/activity view.

All definition text and metadata strings are redacted before JSON serialization:
`*_KEY`, `*_TOKEN`, `*_SECRET`, bare/camelCase/hyphenated API key, token, secret
and password/passwd assignments, Authorization/Bearer values, `sk-`/`ghp_`,
`github_pat_`, Slack `xoxa-`/`xoxb-`/`xoxp-`, AWS AKIA IDs and IPv4/IPv6
addresses become `••••`. This does not
make unapproved files available: `models.json`, `.claude.json`, `.env`,
`openclaw.json`, and Horizon_MCP README/INSTALL are not whitelist entries.
The server rejects any `--host` other than `127.0.0.1`.

Implementation checks and pending review status are recorded in
[`reviews/2026-12-20-agent-definitions.md`](../reviews/2026-12-20-agent-definitions.md).
