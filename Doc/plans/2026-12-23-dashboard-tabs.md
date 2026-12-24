# Plan — dashboard tabs + agent/skill relationships (2026-12-23)

Branch `feat/dashboard-tabs-skills`, base `4547abf`. Scope: `dashboard/*`,
`agents/*.md` frontmatter, a new `skills/installed.json` manifest, this plan.
No build step, no dependencies, Python 3.9+ stdlib only, read-only server.

## 1. Goal

Turn the single scrolling dashboard page into four top tabs, and make the
agent → skill relationship visible and navigable:

| Tab | Id | Content |
|---|---|---|
| 1 (default) | `overview` | Office + Workflow (including Recent runs) — unchanged |
| 2 | `relations` | One card per agent listing the skills it owns; clicking a skill jumps to tab 3; an "unbound skills" group collects skills no agent owns |
| 3 | `catalog` | Skill catalog, three levels: category (collapsed, with count) → skill names → skill intro → SKILL.md detail |
| 4 | `config` | Configured agents, Persona-only, 项目说明, MCP 服务, 触发方式, Model routing, Tools by persona, Live activity — moved unchanged |

Active tab and the expanded skill survive a reload through `location.hash`.

## 2. Source of truth

`skills:` in each `agents/<name>.md` frontmatter is the **only** place the
binding is declared. Values are directory paths relative to `skills/`
(`grill-requirements`, `design/data-visualization`); a leading `skills/` and a
trailing `/SKILL.md` are tolerated and normalised away. Nothing is inferred from
prose, and the registry is not a second source.

Only mappings already stated in the repo are filled; anything uncertain stays
`skills: []` and is listed in the report instead of guessed.

| Persona | `skills:` | Evidence |
|---|---|---|
| `requirements-analyst` | `grill-requirements` | persona body, REGISTRY §2/§3, `WORKFLOW.md` §① |
| `doc-updater` | `chain-check` | persona body ("run `skills/chain-check/SKILL.md`"), `WORKFLOW.md` §⑥ |
| `data-viz` | `design/data-visualization` | persona body Tooling section, REGISTRY §2 |
| all other personas | `[]` | no skill named in their text |

`taste-reviewer` runs the `taste-skill` *Claude Code plugin*, which lives in
`~/.claude/plugins/cache/taste-skill/taste-skill/2.6.0/skills/taste-skill/`
(sibling: `taste-copywriting`), not under this repo's `skills/`. It therefore
cannot be a validated `skills:` entry; it stays empty and is reported.

`agents/data-viz.md` currently points at the mirror
`~/.agents/skills/data-visualization/SKILL.md`; per README ("Skills live in
`skills/` here. Mirrors … are synced, not edited by hand") the body is corrected
to `skills/design/data-visualization/SKILL.md`.

## 3. Installed skills

Third-party skills vendored from `~/.agents/skills` (installed with
`npx skills add`, see `skills/ops/install-agent-skill`) are listed explicitly in
`skills/installed.json`:

```json
{ "installed": ["design/brand", "design/data-visualization", "..."] }
```

Nothing is inferred from file size. The catalog shows these as
`installed`, renders their intro, and the detail API refuses them: there is no
point serving a vendored upstream document, and some are large.

## 4. API

`GET /api/skills` (index, no filesystem paths):

```json
{ "generated_at": "...", "total": 122,
  "categories": [{"id": "design", "count": 27, "installed": 27}],
  "skills": [{"id": "design__data-visualization", "name": "data-visualization",
              "category": "design", "description": "…",
              "installed": true, "has_detail": false, "agents": ["data-viz"]}],
  "agents": [{"name": "data-viz", "file": "agents/data-viz.md",
              "configured_as": [], "skills": ["design__data-visualization"],
              "missing": []}],
  "unbound": ["backend-patterns", "…"],
  "warnings": [] }
```

`GET /api/skills/<id>`:

- `id` is the skill's directory path with `/` replaced by `__`, matched against
  `^[A-Za-z0-9][A-Za-z0-9_-]*$` and then looked up in the scan index. The
  request string is a dictionary key, never a path fragment and never joined to
  a filesystem path — same rule as `/api/definitions/<id>`.
- unknown id (including anything path-shaped or percent-encoded) → `404`,
  no `content` key.
- installed skill → `403`, no `content` key.
- otherwise `200 {ok, id, name, category, format, content}`, content passed
  through the existing `redact()` before serialization.
- unreadable approved file → `503`.

## 5. Validation

`validate_skill_bindings()` resolves every `skills:` entry in `agents/*.md`
against the `skills/**/SKILL.md` scan and returns a list of problems; a unit
test asserts it is empty for this repo, so a typo or a moved skill folder fails
the test run rather than showing a dead link. Manifest entries that match no
skill folder are reported the same way.

## 6. Front end

- Tab bar: `role="tablist"` with four `role="tab"` buttons, arrow-key and
  Home/End navigation, `aria-selected`, and `role="tabpanel"` sections. Existing
  `<section>`s are re-parented, not rewritten.
- Hash state: `#tab=catalog&cat=design,ops&skill=design__brand&detail=1`.
  Unknown values fall back to tab 1. Writing the hash uses
  `history.replaceState` so the back button is not filled with tab clicks;
  `hashchange` re-applies state so an externally pasted link works.
- Catalog levels: category row (collapsed by default, name + count +
  installed count) → skill name list → intro (description, category, used-by
  agents, installed badge) → detail fetched from `/api/skills/<id>`; clicking
  the intro again closes the detail. Installed skills show a note in place of
  the detail affordance.
- Relations tab: one card per persona (ordered configured-first), each listing
  its skill chips; a chip click sets the hash to the catalog tab with that skill
  expanded. Unbound skills are a final group, grouped by category.
- Mobile: tabs replace the old "hide heavy sections below 600px" rule, since the
  content is now split by tab; wide tables keep their existing horizontal
  scroll container. Verified at 390 and 1440.

## 7. Tests and docs

- `dashboard/test_serve.py`: skill scan + id derivation, installed manifest
  honoured (not size), bindings validation clean, `/api/skills` shape and
  absence of paths, unknown id 404 (incl. traversal variants), installed skill
  403 with no content, redaction of skill detail, unreadable file 503.
- `dashboard/README.md`: Routes table gains `/api/skills` and
  `/api/skills/<id>`; a Tabs section describes the four tabs, the hash contract
  and the installed-skill rule; the phone-view paragraph is updated.

## 8. Out of scope

No merge, no push, no deploy. Commit on the branch only.
