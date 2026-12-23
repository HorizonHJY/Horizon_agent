---
name: configure-agent-fleet
description: Use when adding or changing configured OpenClaw agents: per-agent model and tools, channel bindings, spawn allowlists, and a working fleet.
---

# Configure an OpenClaw agent fleet

Use when the user asks for named agents (architect, reviewer, implementer) or per-agent model/tool overrides. Adding a second `agents.entries` entry turns a sole-agent install into a fleet, and fleets fail closed for unmatched channels.

## 1. Inspect before changing

Read the live config, not assumptions:

```bash
python3 - <<'EOF'
import json
c=json.load(open('/Users/horizon/.openclaw/openclaw.json'))
print('entries', list(c.get('agents',{}).get('entries',{}).keys()))
print('ownership', c.get('agents',{}).get('ownership'))
print('bindings', c.get('bindings'))
print('channels', list(c.get('channels',{}).keys()))
EOF
```

Record which channels exist. Every configured channel needs a route to an agent after the change.

## 2. Write one entry per new agent

Each entry needs at minimum `model`, `workspace`, `identity.name`, and a tool policy:

- Read-only reviewer: `tools.allow` = read, ls, exec, process, sessions_list, sessions_history, session_status; `tools.deny` = write, edit, apply_patch.
- Implementer: `tools.profile: "coding"`.
- Create separate entries for the two reviewer jobs: `code-reviewer` for diffs and `reviewer` for agent-roster reviews. Each needs its own persona, so one entry cannot serve both.
- Model form: `{"primary": "anthropic/claude-fable-5-1"}`. Use a plain string only when a strict single model is wanted, because it removes fallbacks.

To let Fable implement, add a separate entry rather than loosening a reviewer's tools: `{"model":{"primary":"anthropic/claude-fable-5-1"},"workspace":"/Users/horizon","identity":{"name":"Fable Builder"},"tools":{"profile":"coding"}}`. Add its id to `main.subagents.allowAgents`; keep the reviewer read-only.

Apply through the `openclaw` tool, one path per call. Do not batch several entries in one message.

## 3. Re-read after every config call

A `config.set` call can report success for only the first path it applied. After each call, read `agents.entries` back and list the keys. For any requested path that is absent, issue a follow-up `openclaw` call for just that path. Repeat until the read-back matches the full plan.

## 4. Preserve channel routing

Before or with the first new entry:

- set `agents.ownership: "explicit"`
- add a binding for every existing channel to the primary agent, for example `{"agentId":"main","match":{"channel":"whatsapp"}}`

Without a matching binding an explicit fleet fails closed, so chat stops answering. Keep the primary agent's model, workspace, and tools unchanged.

## 5. Allow spawning

Set the primary agent's `subagents.allowAgents` to the new ids:

```json
{"main": {"subagents": {"allowAgents": ["architect","reviewer","implementer"]}}}
```

Spawn only ids in that list. Targeting the primary agent itself is rejected even from its own session; the error names the allowed ids.

Create the child working directory before the spawn. A `cwd` that does not exist fails as `spawn <runtime binary> ENOENT`, which looks like a missing CLI but means the directory is absent:

```bash
git -C <repo> worktree add /tmp/<name> -b <branch> main
```

Then pass `cwd: "/tmp/<name>"`. Spawn one child and confirm it starts before launching a batch, because a batch repeats the same failure.

An agent's model policy applies to spawn overrides. If `sessions_spawn(model: ...)` returns `model not allowed`, do not retry the same override: either spawn without an override, or change that entry's `model` with one `openclaw` config write and re-read it. An entry pinned to one model also pins its provider; when that provider fails, switch the entry to a working model instead of re-spawning the batch.

## 6. Verify

- `agents_list` returns every new id with the expected model. A `gpt-5.5` implementer resolves to runtime `codex` implicitly; Fable entries resolve to `claude-cli`.
- `agents_list` omits a new entry until the primary agent's `subagents.allowAgents` includes it; set that field before calling the fleet ready.
- `openclaw status` reports the gateway healthy and the primary agent as default.
- Send one message through each bound channel and confirm the primary agent answers.
- Check the config read-back one last time for entries, ownership, bindings, and allowAgents.

## 7. Loading a persona file

Keep every persona in one repository and make that repository the only source. A new agent starts with a persona file, a registry row, and a review of that change; do not create a persona inline or copy one from another directory.

Set each entry's `description` to `Persona: <absolute path>` so the mapping is auditable. The field is metadata, not an auto-loader: when spawning, still put this in the child brief: `Read <absolute path>/agents/<name>.md and follow it as your role definition.` State the write scope; reviewer personas get "do not edit".

Persona frontmatter `model` often uses Claude Code aliases (`opus`, `sonnet`). These are not OpenClaw model ids; keep them for Claude Code compatibility and record the OpenClaw tier in the fleet registry instead of rewriting every persona. Use a full id only in a persona that OpenClaw alone consumes.

Reviewer personas get read-only tools: allow read, ls, exec, process and session queries; deny write, edit, apply_patch. Implementation personas keep the coding profile.

## Persona-only agents (no OpenClaw entry)

A reviewer or builder that runs only through `sessions_spawn` with a model override needs no `agents.entries` entry. Register it in the persona repo:

1. Start the worktree from the remote tip, not a local checkout that may be behind:

```bash
git -C /Users/horizon/Horizon_agent fetch -q origin
git -C /Users/horizon/Horizon_agent worktree add -q /tmp/hz-<name> -b feat/<name>-agent origin/main
```

2. Add `agents/<name>.md` with frontmatter `name`, `description`, `tools`, and a full OpenClaw `model` id (`anthropic/claude-fable-5-1` for a Fable reviewer, `anthropic/claude-opus-5` for a builder). Reviewers get `Read, Grep, Glob, Bash` and no Write/Edit; builders get `Read, Write, Edit, Bash, Grep, Glob`. In the body name the skill path the persona must read, the report format, and write limits: commit in the worktree, never push, never edit `release.json`.
3. Add a row to `agents/REGISTRY.md` §2, add the filename to the "use full OpenClaw ids" sentence in §3, and add the role row to `AI_TEAM.md`.
4. In `dashboard/definitions.json` the whitelist array is the top-level `agents` key: insert `{"id": "<name>", "title": "<name>", "path": "agents/<name>.md"}` before the `registry` entry. In `dashboard/test_serve.py` update the expected name set and both total-entry counts (agents + six project documents, e.g. 20 → 21 agents and 26 → 27 entries); update "exactly N agent Markdown files" in `dashboard/README.md`. Check with `python3 -I dashboard/test_serve.py` and `git diff --check`.
5. Commit on the feature branch, push the branch, and open a PR (do not push main). Spawn `agents/agent-reviewer.md` on Fable with the worktree path and commit range; fix P1 findings and get the delta re-reviewed before first use. When the verdict is PASS WITH P2, leave the branch as reviewed, report the PR, verdict and P2 list to Horizon, and ask whether to patch P2 first (a persona edit needs his confirmation and a delta review) or merge as-is.

## Workflow or team-roster revisions

When the owner changes the team workflow, stage groups, persona roster, or archives agents, treat every roster surface as one change and start from the remote tip:

```bash
git -C /Users/horizon/Horizon_agent fetch -q origin
git -C /Users/horizon/Horizon_agent worktree add -q /tmp/hz-<task> -b <branch> origin/main
```

1. Edit the named workflow and persona files. Put undecided owner items in the document as `待 Horizon 定` instead of choosing for him.
2. Update every roster surface: `WORKFLOW.md`, `agents/REGISTRY.md` (persona rows, group column, routing table, flowchart), `AI_TEAM.md` §1, persona frontmatter, `CLAUDE.md`, and `rules/common/agents.md`.
3. Update the dashboard whitelist: `dashboard/definitions.json` (top-level `agents` array), `dashboard/test_serve.py` expected names and total-entry counts, and `dashboard/README.md` file count. When a REGISTRY table header changes (for example `Tier` becomes `Group`), update the header lookup in `dashboard/serve.py` with the old header as fallback; otherwise the dashboard silently renders an empty field. Verify with `python3 -I dashboard/test_serve.py` and `git diff --check`.
4. Archive agents with `git mv agents/<name>.md agents/_archive/<name>.md`; do not delete them. Remove archived names from REGISTRY §2, `AI_TEAM.md`, `dashboard/definitions.json`, `dashboard/test_serve.py`, `dashboard/README.md`, `CLAUDE.md`, and `rules/common/agents.md`.
5. When the owner asks for two PRs for one change, create the second worktree from the first branch after its commit, open the first PR against `main`, and open the second PR against the first branch so its diff contains only the second change. Report both links and say the second is stacked; after the first merges, rebase the second branch onto `main` and retarget it.
6. Spawn `agents/agent-reviewer.md` on Fable with the exact worktree and commit range, then read the verdict. No P1 plus P2s is `APPROVE WITH CHANGES`: fix P1 and delta-review, or record P2s and ask the owner whether to merge as-is. Show the owner the diff summary and verdict before any merge; do not merge to `main` until the owner confirms.

## 8. Apply a roster review

When the user approves a multi-file persona review:

1. Edit each finding with an exact replacement; one finding per edit.
2. Keep Claude Code model aliases as aliases; fix the registry mapping instead of rewriting every file.
3. After the edits, grep for the removed terms and confirm only intentional mentions remain: `grep -rn "old-tool-name\|old-domain" agents/ rules/`.
4. Commit the persona changes with the reason, then push.

A reviewer that also holds Write/Edit is a configuration defect; remove the write tools before treating the review as complete.

## Provider auth: subscription vs API key

A Codex/OpenAI agent can fail with `401 Incorrect API key provided` even when the subscription OAuth profile is valid, because an older API-key profile is still the default. A 401 that names a key is an auth-profile problem, not a rate limit.

```bash
openclaw models auth list --agent implementer
openclaw models auth order set --provider openai --agent implementer <oauth-profile-id> openai:default
```

If the API-key profile is invalid, remove it so the runtime cannot pick it:

```bash
openclaw models auth logout openai:default --agent implementer --yes
```

Then set the entry to a model the subscription serves (for Codex, `openai/gpt-6-astra`), re-read the config, and prove it with a one-line probe spawn. Auth order alone may not reach the codex runtime; removing the invalid profile is what makes the OAuth account the only choice.

Changing an agent's configured default model runs a live inference test against that agent's own auth store. When the provider is authenticated only for another agent, the write is refused with `No API key found for provider ... Auth store: .../agents/<id>/...`; keep the working default and pass `model` explicitly on `sessions_spawn`, reading back `modelApplied` and `resolvedModel`, or configure that agent's auth first. Do not edit `openclaw.json` to bypass the check.

## Failure handling

If a channel can no longer route after the change, restore the previous `agents.entries` and `bindings` and report which channel failed. Do not leave chat broken while debugging.

If the `openclaw` tool returns the Claude 5-hour limit, that call applied nothing: re-read the config, keep the paths already written, and schedule the remaining writes for after the reset instead of retrying in a loop.