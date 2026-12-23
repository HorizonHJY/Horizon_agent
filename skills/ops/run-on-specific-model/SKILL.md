---
name: run-on-specific-model
description: Use when work must run on a named model such as Opus, or a switch reports success while status keeps the old model; run it there and prove which model ran.
---

# Run work on a named model and prove it

`session_status(model=...)` sets a session override that answers `changedModel: true`
while the session keeps running the old model, shown in status as
`⏳ live switch pending` with `Auth: api-key (<old provider>)`. A pending switch is
not a switch. Dispatch work through a path whose result names the model.

## Same-turn trap

The override only governs the next turn. Switching and then continuing to write code in
the same turn runs that code on the old model while status already reads the new one, so
the work gets credited to a model that never touched it. Before the first edit of a
request, run `session_status` and read the model line; if it is not the required model,
stop and either dispatch the edit to a subagent as below or switch and end the turn so
the next turn starts on it. Re-check on every new request rather than once per session:
a long session, a compaction, or a gateway restart drops the pin back to the configured
default without announcing it.

## Procedure

1. Check the model is usable before promising anything.

When the owner names a version that is not declared (for example Opus 5.5,
Sonnet 5.5, or GPT-6.2 Sol), do not silently map it to the closest id. List the
declared ids, name the closest match, and ask for the exact id or an explicit
mapping. Update the workflow and registry docs only after that confirmation.

```bash
claude auth status --json                          # loggedIn:true, subscriptionType
openclaw plugins list | grep -iE "anthropic|claude" # anthropic plugin enabled
openclaw models list --provider anthropic           # model rows present
claude -p "reply ok" --model <exact-id>            # this id answers right now
```

A printed answer does not prove the id ran. The CLI can emit a warning such as
`[claude-code:unrecognized_model] {"model":"claude-fable-5-2"}` and then answer
from the fallback model, exiting 0 with text. Treat any `unrecognized_model` (or
similar) line as the id being unavailable, even when the command prints `OK`.
Upgrading the CLI and running `openclaw models refresh` does not necessarily add
the id either: check `openclaw models list | grep -i <family>` and count only a
catalog row plus a warning-free probe as evidence.

A usage limit belongs to one model id, not to the provider: `claude -p` answering `You've reached your <Model> limit` still leaves a sibling id such as `claude-opus-4-7` answering `ok`. Probe the id you intend to dispatch, and put the work on a sibling that answers instead of spawning a child that will die on the same limit. A reply such as `Fable 5.1 requires usage credits` is a different refusal: that id's credits are spent, not a timed window, so probe the sibling you will actually use before dispatching instead of waiting for a reset.

An expired login is account-wide: `Failed to authenticate: OAuth session expired and could not be refreshed` from one `claude -p` means no Claude id can run, so stop probing siblings and finish the task on the default model, telling the owner the Claude login needs refreshing. A spawn accepted earlier proves nothing here: `modelApplied:true` records routing, not a live auth check, and a child can work for ten minutes before dying on it. Run the single `claude -p` probe before dispatching a long job, not after the child fails.

Re-authenticate instead of waiting when the CLI is signed out. `claude auth status --json` reporting `loggedIn:false` with `authMethod:"none"` is a signed-out CLI, not a spent window: no model id answers until someone signs in. Start `claude auth login --claudeai` in a pty with a long `timeoutSeconds`; it opens a browser on the host and then waits on stdin for the code that browser shows, and the authorize URL's embedded code is redacted from tool output, so hand the URL to a browser without reading it: point `BROWSER` at a script that writes its argument to a file, run the login, then open that file.

```bash
printf '#!/bin/sh\nprintf "%%s" "$1" > /tmp/claude_oauth_url.txt\n' > /tmp/claude_open_browser.sh
chmod +x /tmp/claude_open_browser.sh
BROWSER=/tmp/claude_open_browser.sh claude auth login --claudeai   # pty, long timeout
open "$(cat /tmp/claude_oauth_url.txt)"
```

Open it in the system browser, which holds the owner's claude.ai session. The gateway's own controlled browser is a separate profile with no Claude login: the same URL there redirects to `claude.ai/login`, so driving that browser cannot finish OAuth without the owner's credentials. A localhost redirect target means approving in the signed-in browser completes the login with no code to send; a page that shows a code instead is pasted into the waiting pty. Credit Claude again only after `claude auth status --json` reports `loggedIn:true` and one `claude -p "reply ok" --model <id>` answers.

When the login is abandoned (no owner at the machine, a captcha only they can solve), stop it by PID rather than by process session: the pty session can answer `No active session found` while the CLI still holds its callback port. `lsof -nP -iTCP:<port> -sTCP:LISTEN` names the PID, `kill <pid>` releases the port, and `pgrep -f "claude auth login"` confirms nothing is left waiting.

A model that answers through the CLI can still be refused by dispatch: `sessions_spawn` returns `model "<id>" is not usable: model not allowed`, because the model map and the policy allowlist are separate lists. Read the list, then patch it with the full array plus the new id, dry-run first.

A different refusal, `model "<id>" is not usable: The native runtime no longer offers <id>. Refresh the model catalog and choose again.`, means the id was withdrawn from the provider catalog, not blocked by policy. Run `openclaw models refresh`, list the provider's ids (`openclaw models list | grep '^<provider>/'`), and spawn with the newest listed sibling of the same family; state the substituted id in the report. Do not add a withdrawn id to the allowlist.

```bash
openclaw config get agents.defaults.modelPolicy.allow
openclaw config patch --file /tmp/model-allow.patch.json5 --dry-run
openclaw config patch --file /tmp/model-allow.patch.json5   # applies without a restart
```

The patch file is `{agents:{defaults:{modelPolicy:{allow:[<every existing id>, "<new id>"]}}}}`; arrays replace wholesale, so keep the current entries. Prove the change by dispatching a one-line smoke task and requiring `modelApplied:true` plus a real answer, not by the CLI alone.

2. Delegate the whole job to the model as a subagent; its receipt names the resolved model.

```
sessions_spawn({agentId:"main", model:"anthropic/claude-opus-4-7",
               context:"isolated", mode:"run", cwd:"<repo>",
               runTimeoutSeconds:1800, cleanup:"keep", task:"<full brief>"})
```

Read `resolvedModel` and `modelApplied:true` from the receipt. Give `taskName` only lowercase letters, digits, `_` or `-`; a name containing a space is rejected before the child starts, so omit the field when unsure rather than retrying blind. Wait with
`sessions_yield`; the child's final reply arrives as a completion event.

3. Smoke-test one headless turn when you need a fast answer.

```bash
openclaw agent exec --model anthropic/claude-opus-4-7 --json --timeout 120 "reply with exactly OPUS_OK"
```

The JSON envelope carries `model` and `provider`, and stderr prints
`[agent/cli-backend] cli turn: provider=claude-cli model=claude-opus-4-7`.
`openclaw agent exec` has no `--agent` option; pass `--cwd` to set the workspace.

4. Accept only model-identifying evidence: `provider:"anthropic"` plus the model id in
the envelope, the claude-cli log line, or a cost delta matching Claude pricing.
`changedModel:true` alone proves nothing.

5. Return the session to the default model when the work is done, and say in the reply
which model actually ran.

```
session_status(model="default")   # DeepSeek V4 Flash is this user's default
```

6. Fall back without stalling when the named model reports a usage limit. A reply such as
`You've hit your session limit · resets 1pm` means the plan window is spent: do not
retry that model in this run, finish the same task on the default model, and verify
with `view_image` plus the numeric checks the task already has, then say which model
actually did the work. A child that stops on the limit may be anywhere in the close-out:
read `git log --oneline -3`, `git status` and `gh run list --limit 3` before writing
anything. When it already committed and pushed, verify the deploy and the screenshots
instead of rebuilding; when the edits are uncommitted, run `git diff`, finish only the
missing verification, build, commit and deploy from that state. Do not re-dispatch the
same brief — a fresh child rewrites code that already works. Name the parent's model
in the delivery report as the one that completed the child's work. An explicit pin also puts the session in strict mode, which
disables the configured fallback chain, so a pinned session errors out instead of
degrading. Reset the pin with `session_status(model="default")` when the task ends,
and keep the alternates in `agents.defaults.model.fallbacks` (the named model first,
a second provider behind it) so the next limit degrades on its own.

7. Clear stale routing when switches stay pending across turns. A session can hold a
route to a runtime that was unavailable when the pin was written; `openclaw doctor --fix`
repairs it but refuses to run inside the gateway process tree, so treat it as an operator
step from an external terminal.

8. Commission a blind review on that named model when the user asks for a review without stating the defect. Pass the repository path, the file list with line ranges, and the question only; never the user's complaints, a suspected cause, or findings already in hand, or the review just confirms the hint. Name the layers to inspect so a code read does not replace a behavioural review: state sync, optimistic update and rollback, loading and error feedback, double-click races, dismissal by outside click, Esc and route change, keyboard and aria, mobile hit area, z-index and overflow clipping, empty states, and copy consistency. Forbid edits and commits. Require a ranked list where each entry gives file:line, the symptom, why it costs the user, and a one-line fix, split into real bugs and polish, ending with the three fixes worth doing first. Check `resolvedModel` on the receipt before calling it that model's review. Review the fixes the same way once they land: acting on a review creates new surface — a relaxed shared class, a state rule that contradicts a stored default — so tell the reviewer to read the current files rather than the diff. A first pass that finds ten issues does not clear the change; the pass over the fixed state does.

9. Name which model produced which deliverable when asked after the fact. A review or plan produced by the named model does not make the code written from it that model's work, and claiming otherwise is a false report: list the files or commits each model actually produced. When the standing rule sends code changes to the named model, dispatch the edit there. Disclosing that a small edit ran on the default model is not a substitute for running it on the named model: "it was only a few lines" is the exact case where the rule gets skipped and the user has to correct it a second time. A one-line CSS or JSX change still goes through a subagent with the model override, and the parent verifies the build, the diff, and the screenshot afterwards. Read `git status` as part of that check: a child that needed a dev server often leaves a temporary port or proxy edit in `vite.config.js`, and it must be reverted before the commit so the diff holds only the intended change. A build, a diff and a screenshot still do not prove behaviour: a child's summary can arrive truncated, and its own test can be ordered so the case it names proves nothing. Run one end-to-end flow yourself on the parent side, taking endpoint paths from the route decorators (`grep -n "_bp.route" Backend/Controller/*.py`) rather than from the brief or from memory, then report what you observed.

## Notes

- Claude here runs through the native Claude Code login (`claude-cli` runtime), so it bills
the user's Claude subscription rather than an API key.
- An Opus subagent can see images; the default chat model cannot. Delegate image
inspection to it (see `inspect-images`).
