# Agent dashboard

A one-file local page that shows the Horizon_agent roster, who does what, which
tools and models each persona uses, and what OpenClaw is running right now.
Read-only: it renders the repo's files, it never edits them.

## Run

```sh
cd /Users/horizon/Horizon_agent          # or any checkout / worktree
python3 dashboard/serve.py               # http://127.0.0.1:8899/
python3 dashboard/serve.py --port 9000   # other port
python3 dashboard/serve.py --check       # print /api/agents JSON, no server
```

Python 3.9+ standard library only. No build step, no packages, no auth, binds
127.0.0.1 only. Stop with Ctrl-C.

## Routes

| Route | What |
|---|---|
| `/` | `dashboard/index.html` (vanilla HTML/CSS/JS, auto-refreshes every 30 s) |
| `/api/agents` | Roster JSON parsed from `agents/*.md` frontmatter and `agents/REGISTRY.md` |
| `/api/active` | Current OpenClaw activity from the CLI; `{"available": false, ...}` when no CLI works |
| `/healthz` | `{"ok": true}` |

## Sections and their source of truth

| Section | Shows | Source of truth |
|---|---|---|
| Header | time of last refresh, registry `Last updated` date | `agents/REGISTRY.md` |
| Task pipeline | the 8 stages Intake → Requirements → Approval → Plan → Implement → Review → Deploy → Daily CTO, with the persona per stage; the note under it is REGISTRY §6 verbatim | `WORKFLOW.md`, `agents/REGISTRY.md` §6 |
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

## Activity probe

`/api/active` tries, in order, and never fails the page:

1. `openclaw subagents list --json` (not a command in OpenClaw 2026.10.x; the
   negative result is remembered for the process lifetime because the CLI takes
   ~15 s to reject an unknown subcommand).
2. `openclaw sessions --json --all-agents --active 240 --limit 100` (works; ~2 s).
3. Otherwise `{"available": false, "note": ...}`.

Results are cached for 10 s and warmed once at startup. The "Probe details"
disclosure in the page shows which command answered.

## Parsing notes

- Frontmatter is the `---` block at the top of each persona: `name`,
  `description`, `tools` (JSON list), `model`. No YAML library; a small subset.
- `REGISTRY.md` is split on `## ` headings; the first markdown table in the
  "configured agents", "personas in this repo" and "model routing" sections is
  read. Backticks are stripped from cells. If a column is renamed the JSON field
  becomes empty rather than the page breaking.
- A persona listed in REGISTRY §2 with no file shows up under `warnings` in
  `/api/agents` and in the page footer.
