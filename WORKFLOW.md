# Team Workflow

Owner: Horizon. Adopted 2026-12-06. Reorganized into six groups 2026-12-22.

Review conclusions and current state: [`AI_TEAM.md`](AI_TEAM.md).

Default pipeline for any non-trivial task. The work is organized as six groups;
each group has its own persona files, and roles are not collapsed into one
prompt.

```
main 接单 → ① 需求组 → Horizon 批准 → ② 计划组 → ③ 开发组
         → ④ 测试组（代码评审） → ⑤ QA 组（验收） → ⑥ 部署组
```

## Pipeline

**0. Intake** — main (小思, DeepSeek). Read the message, restate the goal,
constraints, and open questions. Do not write code yet. Hand the request to
① 需求组.

### ① 需求组 — Requirements

Persona: `agents/requirements-analyst.md` (Sonnet 4.6), skill:
`skills/grill-requirements/SKILL.md`.

- Load the skill before asking anything, then research the repo, docs and code
  first; never ask Horizon for a fact that can be looked up.
- Ask in rounds: at most five short numbered questions per round, each with a
  recommended answer so "yes" accepts it. The number of rounds is not capped —
  keep going until nothing is left undecided.
- Output a requirement confirmation: numbered, observable, testable
  requirements, each with its **预期结果** and **how QA will verify it**.
  Read it back to Horizon before handing off.
- For any UI change, state the page, the exact location, and whether it starts
  open or collapsed; Horizon confirms the placement before work starts.
- When the request touches tables, columns, indexes, migrations, retention or a
  growing query, include a DB impact section and ask
  `agents/database-reviewer.md` for a read-only snapshot.
- Read-only. Does not design, plan, or write code.

**Approval gate** — Horizon says 可以执行. Nothing is planned or built before
this.

### ② 计划组 — Plan

Persona: `agents/planner.md` (Fable 5.1). `agents/architect.md` and
`agents/database-reviewer.md` join as needed.

- Start with a reuse audit: the existing components, endpoints and patterns this
  feature should reuse. A new control or table is the last resort.
- File-level plan, risks, test plan, review checkpoints. No code.
- When the change touches both frontend and backend, fix the interface contract
  first — endpoint, method, request/response schema, error codes, one example
  JSON — and name the single owner of shared files (API client, i18n
  dictionary, type definitions). A plan without the contract does not enter
  implementation.
- Any schema or migration step needs a read-only snapshot and verdict from
  `agents/database-reviewer.md` first.
- **分给哪个开发小组**: name the sub-group (frontend / backend / quant /
  platform), the difficulty per subtask, and the shared-file owner.
- **QA dry run 脚本**: the exact commands and steps QA will run, what to look
  at, and the expected result per requirement id.
- 待 Horizon 定：计划是否要先给 Horizon 过目再进开发。

### ③ 开发组 — Development

Persona: `agents/implementer.md` (Opus 5; Codex per plan difficulty when
available). Sub-groups: frontend / backend / quant / platform.

- One implementer takes a feature from frontend to backend. Do not split one
  feature into a frontend task and a backend task.
- Chart-only subtasks go to `agents/data-viz.md`; a feature with chart and
  non-chart work stays with one implementer.
- At present the Codex CLI is not logged in, so all implementation goes to
  Opus 5. Once Codex is available, the plan marks each subtask's difficulty:
  hard (auth, money, data, permissions, migrations, concurrency, or unclear
  scope) → Opus 5; clear scope with explicit acceptance criteria → Codex
  (`implementer` persona + `sessions_spawn` model override `openai/gpt-6.1-sol`;
  id unverified — confirm in gateway before first spawn).
- Large features may be split into independent features and run in parallel,
  but split by feature, never by layer; only the owner named in the plan edits a
  shared file. Small changes (one endpoint + one component) stay with one
  implementer.
- Implement the approved plan exactly; run build and tests; commit on a branch;
  do not push.
- 待 Horizon 定：是否引入 lint 工具（ESLint / ruff）作为开发组的提交前门槛。

### ④ 测试组 — Code review

Persona: `agents/code-reviewer.md`, in its own visible session, isolated
context, spawned by main — never by the implementer.

- The reviewer model must differ from the author's model: Opus 5-written →
  Fable 5.1; Codex-written → Opus 5, except auth / money / data / permissions
  changes go to Fable. When Fable quota is tight, Opus 5-written changes may use
  Sonnet, but the four sensitive classes still wait for Fable. Other authors:
  Fable-written → Opus 5; Sonnet-written → Fable 5.1.
- Review the diff against the plan and the requirement confirmation. P1 must be
  fixed; P2 is recorded.
- Path reviewers join by what the diff touches: `agents/python-reviewer.md` for
  Flask/Python, `agents/database-reviewer.md` for models, migrations or raw SQL,
  `agents/security-reviewer.md` for auth, input and secrets.
- A diff that touches a frontend file also goes to
  `agents/frontend-reviewer.md` (改了前端文件的 diff 同时交给前端审查) on
  Sonnet 4.6, or Fable when the author was Sonnet. It runs
  `tools/frontend-review/token-lint.mjs` over the added lines, then checks
  tokens and contrast, 390/1440 layout, motion, accessibility basics and
  component consistency. It reads code and runs unit tests only — screenshots,
  layout measurement and the browser gates belong to ⑤ QA 组, and anything it
  could not check is listed under 限制.
- A diff touching `Friends.jsx` chat rendering must be opened at 390 width
  against a conversation that contains a card message, and the reviewer must
  confirm the page renders instead of a blank screen.
- Verdict: **SHIP / DO-NOT-SHIP / ASK**. `ASK` means the diff cannot be judged
  without an answer from Horizon or the planner; it blocks like DO-NOT-SHIP
  until answered.
- Read-only. An implementer that cannot reach a reviewer stops at a branch
  commit marked unreviewed.

### ⑤ QA 组 — Acceptance

Personas: `agents/requirements-analyst.md` in Acceptance mode (Sonnet 4.6,
read-only) and `agents/e2e-runner.md` (run-only: runs the dry-run script and
the e2e suite, does not change product code).

- Walk the requirement confirmation item by item against its **预期结果**, not
  against the diff.
- Run the plan's QA dry-run script, the 390/1440 route smoke, and measure the
  layout at both widths (text/background contrast, no overflow, nothing
  clipped). Take screenshots.
- Evidence goes in the repo: `Doc/fix-shots/<date>-<topic>/` for screenshots and
  measurements, `Doc/log.md` for the result. A path under `/tmp` is not
  evidence.
- Verdict: **ACCEPT / REJECT**, with the missing or unverified items named.
- 待 Horizon 定：发版前是否每次都要把截图交给 Horizon 过目。

### ⑥ 部署组 — Release

Persona: `agents/doc-updater.md` (Sonnet 4.6) for the document gate; main
merges, deploys and verifies.

**上线检查（必须）**

- 凡涉及数据落地或部署流程的改动，上线前必须在 EC2 上用真实数据从头跑一遍（包括 `--land`），把真实输出贴给 Horizon，才算完成。

- `doc-updater` runs **发版前文档检查** (the Horisation 「Before Every Push」
  table) and the `skills/chain-check/SKILL.md` list, and reports what is missing.
- main merges, deploys, verifies the live bundle, and reports commits, tests,
  reviewer and remaining P2s. Deploy is done only when the run conclusion is
  success and `/api/version` returns the pushed sha; a failed or rolled-back run
  is reported in the same turn, and any promised "I will confirm" is delivered
  or retracted.
- Before merging, read the implementer's evidence README; any item marked
  "pending with parent" (database-reviewer, real-device check) is resolved or
  named as skipped in the ship report.
- Before merging, check that this entry's 「评审」 line in `Doc/log.md` matches
  the merge commit's `Reviewed-by:` trailer; a child session's "unreviewed" is
  replaced by the parent with the actual review result, or no release is cut.

### Daily and weekly review

- **Daily review** — 21:30, Fable + `agents/cto.md`. Review the day as CTO:
  shipped vs promised, rework, process, technical debt, and a score. If the
  process itself is the problem, propose exact agent-md edits with the reason
  and trade-off; apply them only after Horizon confirms. "No material issues"
  is a valid answer; do not invent problems.
- **Weekly review** — Horizon's own summary and evaluation of the week. This is
  not an agent job and has no automation.

## Rules

- No implementation before Horizon's explicit approval.
- Every code change passes the 测试组 gate before push (reviewer model ≠ author model).
- main does not commit app code itself. A change too small to brief an
  implementer still gets a review before the release step; `scripts/release.mjs`
  refuses to bump when HEAD lacks a `Reviewed-by:` trailer or an explicit
  `Unreviewed: <author model>` trailer.
- Report the author model and the reviewer in the final message.
- Review verdicts and P2 lists are committed to the repo (Doc/fix-shots/<date>-<topic>/verification.md or Horizon_agent/reviews/). A path under /tmp is not a review record.
- Docs-only or typo-only work may skip groups ① to ⑤; say so in the report.
- A new UI control that duplicates an existing pattern (badge picker, modal,
  sheet, row menu) is a design defect, not a feature.
- Keep the requirement confirmation visible; review and accept against it, not
  only against the diff.
- A fix that patches one consumer of a shared data shape (timestamps, ids, enums) lists every other consumer in the report and states whether the fix lands at the source or why not.
- A follow-up fix for a recorded P2 is a code change like any other: it gets its own review record before push, and the ship report names the reviewer or states "unreviewed" in the first line. "The reviewer already described the fix" is not a review of the fix.
- Bug fixes are not exempt from the gate. A bug brief states the device, the
  reproduction steps, the expected result and the acceptance check. When the
  same symptom is fixed a second time, the brief first states the root cause and
  what the previous rounds tried, so a fix cannot loop on the same guess.
- A page change ships only with a route DOM smoke (loads each touched route at
  390 and 1440, zero pageerror/console error, non-empty root) and an interaction
  smoke for its primary action. A PR merged from a claude.ai Code thread is a
  code change like any other: it needs one review record before merge, or the
  PR title carries `skip-review` and Horizon accepts the risk in writing.
- Every push that changes app code bumps `release.json`; deploy is complete only
  when `/api/version` returns that sha. A fix report answers whether the previous
  round's P2 is related before proposing a new fix.
  The stamped `git_sha` must equal the commit main is deployed from:
  merge feature branches with squash or fast-forward, or have the deploy
  workflow write the sha at build time. A mismatch is a failed deploy check.
- Mobile keyboard, safe-area and viewport changes are held to one real-device
  check on iPhone PWA before the release bump; Chromium emulation is not evidence
  for these behaviors.

## Scoring (placeholder)

Horizon will define the formal system. Until then:

- Daily CTO 1–5 per group; Horizon's weekly review is the official evaluation.
- Low-quality output is recorded and visible to the team.
- The daily CTO review notes material misses and rework; no padding.

## Role files

| Group | Persona | Model |
|---|---|---|
| Intake | main | DeepSeek |
| ① 需求组 | `requirements-analyst` + `skills/grill-requirements` | Sonnet 4.6 |
| ② 计划组 | `planner` (+ `architect`, `database-reviewer` as needed) | Fable 5.1 |
| ③ 开发组 | `implementer` (+ `data-viz` for chart-only subtasks) | Opus 5 (Codex per difficulty when available) |
| ④ 测试组 | `code-reviewer` (+ `python-reviewer`, `database-reviewer`, `security-reviewer`, `frontend-reviewer` by path) | model ≠ author (Opus 5 → Fable 5.1; Codex → Opus 5, Fable for auth/money/data/permissions); `frontend-reviewer` Sonnet 4.6 |
| ⑤ QA 组 | `requirements-analyst` (Acceptance) + `e2e-runner` | Sonnet 4.6 (read-only) |
| ⑥ 部署组 | `doc-updater` + main | Sonnet 4.6 / DeepSeek |
| Daily review (21:30) | `cto` | Fable 5.1 |
