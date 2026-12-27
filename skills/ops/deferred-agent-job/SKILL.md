---
name: deferred-agent-job
description: Schedule an agent job for a later time or a repeating schedule (a 03:30 fix, a reminder): cron add with model and explicit delivery, then prove it ran.
---

# Schedule an agent job and prove it ran

Use when the owner names a future time plus work to do then ("凌晨 3:30 让 fable 去修"), or a repeating task ("每天 10:00 给我一个点子").

1. Write the prompt as if the job runs with no memory of this conversation. A cron run starts in its own session, so include the repository path, the files or scope, the local test loop, the acceptance check, and what to report. A prompt that says "fix the issues we discussed" reaches an agent that never saw them.
2. Put the working model on the job, not in the prompt: `--model anthropic/claude-fable-5-1`. A model missing from `agents.defaults.modelPolicy.allow` is refused at dispatch; add it first (see `run-on-specific-model`).
3. Create it with explicit delivery:

```bash
openclaw cron add "<name>" "<full prompt>" \
  --at "2026-11-11T03:30:00" --tz America/Chicago \
  --session current --model anthropic/claude-fable-5-1 \
  --channel whatsapp --to +<owner> --account main --announce \
  --best-effort-deliver --delete-after-run
```

`--at` takes an ISO local time with `--tz`, or a duration such as `2m`. Omitting `--to` fails closed with "Refusing implicit isolated cron delivery": the job cannot tell which conversation to answer. Pass `--channel`, `--to` and `--account` every time. Use `--delete-after-run` on one-shots so a retry cannot fire twice.

When the prompt contains backticks or `$()`, do not pass it as a double-quoted shell argument: the shell runs command substitution and silently removes those commands from the stored job. Write the prompt to a file with the `write` tool, then pass `--message "$(cat /tmp/job-message.txt)"`. After adding, run `openclaw cron get <id>` and grep for the key commands (`git diff`, `npm run build`) to prove they survived. A job that lost its commands still schedules and still reports success at creation.
3b. Read `deliveryPreview` in the add result before reporting the job. It shows the resolved channel and target. `delivery.channel` is validated against configured accounts, so a job owned by an offline account rejects any other channel (WhatsApp-owned jobs answer `delivery.channel must be one of: whatsapp`). When the resolved route is offline, keep the announce route and add to the prompt: `Also save the full result to <absolute path> so it survives a delivery failure.` Relay that file from the main session instead of fighting the channel validation.

3c. To wake the same conversation with its full context, add a main-session systemEvent instead of a detached run: `automations` action `add` with `sessionTarget: "main"`, `payload: {kind: "systemEvent", text: "<full instructions>"}`, `wakeMode: "now"`, and no `delivery` block. The scheduler rejects delivery on main jobs with `cron channel delivery config is only supported for sessionTarget="isolated"`; the wake replies in the conversation anyway. From the CLI the equivalent is `openclaw cron add "<name>" --at "<ISO>" --session main --system-event "<full instructions>" --delete-after-run`; verify the add result shows `sessionTarget: main` and a future `nextRunAtMs`. If you finish the work before the scheduled time, remove the job (`automations` action `remove`) so the wake cannot run the same review twice; an `at` job with `deleteAfterRun` removes itself only after it fires.

4. Confirm the stored time decodes to the intended local time before reporting it:

```bash
openclaw cron get <id> | grep nextRunAtMs
python3 -c "import datetime;print(datetime.datetime.fromtimestamp(<ms>/1000))"
```

5. After the scheduled time, look for a run entry, not a clock reading:

```bash
openclaw cron runs <id>
openclaw cron status
```

A run entry carrying `delivered: true` and `messageToolSentTo` proves the job ran and reached the chat. An empty `runs` list while `nextRunAtMs` sits in the past means the scheduler has not started it yet; keep waiting and do not report the work as done. `state.runningAtMs` marks a run in progress. When `cron get <id>` answers `Automation not found` and the job used `--delete-after-run`, it already ran and removed itself: check the chat for the artifact instead of creating a second delivery job, which sends the same file twice. A job that still exists with an empty `runs` list is pending, not dead: wait for its run before adding a replacement, or the chat receives the same files twice. Poll `cron runs` before deleting a job whose delivery you have not confirmed.
6. Report to the owner when the job is created: the local time, the model, the scope, and what will be sent back. At completion, send the artifact the job produced (commit hash, deploy status, screenshots), not just a summary of what the prompt asked for.

## Overnight queue

When the owner says "work through the night" or names a stop time, do not rely on one long turn to stay alive. Write the task list to `Doc/overnight-queue.md` with a status per item, then schedule a main-session systemEvent every 60-90 minutes until the stop time. Each wake reads the queue, does the next approved task, updates the file, and reschedules while work remains. A single turn that dies at the first child completion leaves every later task untouched; the queue plus wake is the continuity.

## Rules

- Keep a repeating job's prompt stable and idempotent: it re-reads data each run and must not repeat yesterday's output.
- When the job changes code, the prompt must carry the full close-out: restore debug edits, precise `git add`, `npm run build`, commit with the record in the body (`constitution/coding.md` Rule 3), push, and wait for the deploy to report success.
- Never schedule a job to run `openclaw update`, install packages globally, or restart the gateway.
- A subagent completion reply cannot attach a file: `message` refuses `media` and `attachments` there with "Completion source replies cannot use the ... argument". Deliver from a one-shot job instead — a cron run is its own turn, so the restriction does not apply. Put every absolute file path, the target and the caption in the prompt:

```bash
openclaw cron add "<name>-files" "把 <abs path 1>、<abs path 2> 作为附件发给 owner：用 message 工具，目标 <owner>，channel whatsapp，正文 <caption>。发完就结束。" \
  --at 1m --session current --channel whatsapp --to +<owner> --account main \
  --announce --delete-after-run --best-effort-deliver
```

Prove it with `openclaw cron runs <id>`: `delivered: true` and `messageToolSentTo` naming the chat mean the file landed. Send the text summary from the current turn either way; the job exists only to carry the attachment.
