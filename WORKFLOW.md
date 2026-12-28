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
- 新页面、新场景、素材、整体改版先过 `agents/frontend-designer.md`（Fable 5.1），出一页设计说明和样稿后再进开发；改间距、对齐、按钮大小这类小修直接给 `agents/frontend-developer.md`（仍过 ④ ⑤）。拿不准的算前者。
- 前端初稿（设计说明和样稿）由设计师自己过完 `agents/lessons/frontend.md` 的样稿关卡（目前的内部审查就是这一步自查）后直接进开发，不用每次都给 Horizon 看；只在有拿不准的地方才问他。上线前的截图照旧每次都发，等他点头才上线（见 ⑤）。
- **分给哪个开发小组**: name the sub-group (frontend / backend / quant /
  platform), the difficulty per subtask, and the shared-file owner.
- **QA dry run 脚本**: the exact commands and steps QA will run, what to look
  at, and the expected result per requirement id.
- 计划不用先给 Horizon 看，但每份都必须存档，出问题时回查。存档位置：各项目仓库的 `Doc/plans/<日期>-<主题>.md`（不放总部，总部是公开仓库）。

### ③ 开发组 — Development

Persona: `agents/implementer.md`. Sub-groups: frontend / backend / quant /
platform.

- One implementer takes a feature from frontend to backend. Do not split one
  feature into a frontend task and a backend task.
- Chart-only subtasks go to `agents/data-viz.md`; a feature with chart and
  non-chart work stays with one implementer.
- Frontend-only subtasks other than charts go to `agents/frontend-developer.md`
  (Opus 5 by default; the difficulty rule below may still route a clear small
  fix to Codex with this persona). A feature that also changes the backend
  stays with one implementer, who reads `agents/lessons/frontend.md` first.
- The plan marks each subtask's difficulty: hard (auth, money, data,
  permissions, migrations, concurrency, or unclear scope) → Opus 5; clear scope
  with explicit acceptance criteria → Codex (`implementer` persona + spawn model
  override `openai/gpt-6.1-sol`; `openai/gpt-6-sol` is also observed). Both
  Codex models are configured and in use.
- Large features may be split into independent features and run in parallel,
  but split by feature, never by layer; only the owner named in the plan edits a
  shared file. Small changes (one endpoint + one component) stay with one
  implementer.
- Implement the approved plan exactly; run build and tests; commit on a branch
  with the record in the commit body (`constitution/coding.md` Rule 3); do not
  push.
- 不新增 ESLint / ruff；前端颜色 token 由 ④ 测试组的 token-lint 检查。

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
  tokens and contrast, motion, accessibility basics and component consistency.
  It opens no browser — screenshots, layout measurement and the browser gates
  belong to ⑤ QA 组, and anything it could not check is listed under 限制.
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
- Run the plan's QA dry-run script and the acceptance steps in the project's
  `projects/<project>.md` record. Take screenshots and record the measurements
  there.
- Evidence goes in the repo: `Doc/fix-shots/<date>-<topic>/` for screenshots and
  measurements, the commit's 验证 line for the result. A path under `/tmp` is not
  evidence. 项目档案（`projects/<project>.md`）另有规定的，按项目档案。
- Verdict: **ACCEPT / REJECT**, with the missing or unverified items named.
- 任何画面截图（含第一版草稿）发给 Horizon 前，先过 `agents/lessons/frontend.md` 开头的样稿关卡：自己打开 390 和 1440 截图逐条看，有一条不过就不发：作者自己先改；QA 发现的记 REJECT 退回开发。Horizon 指出的画面问题由处理的人写进汇报，main 记进同一文件。
- 开发完先由 agent 自己验收；验收通过后把截图发给 Horizon；Horizon 看完说没问题，才能上生产。没等到他点头不上线。项目验收档案明确写明无生产目标、可 agent 自验收的例外，按项目档案执行。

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
- Before merging, check that the `Reviewed-by:` line (PR description or merge
  commit) states the actual review result; a child session's "unreviewed" is
  replaced by the parent, or no release is cut. Check too that the commits carry
  the record and the PR leaves the project's log alone (Rule 3).

### Daily and weekly review

- **Daily review** — 21:30, Fable + `agents/cto.md`. First write the
  project logs that are the CTO's from the day's commits, then review the day:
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
- **GitHub 跑过的不再手动重跑。** `projects/<project>.md` 列出的 GitHub 检测盖住的单元测试和构建，④ ⑤ ⑥ 只看 PR 最新提交上的结果。红了、没跑或没跑完都不算通过；评审时还没开 PR，就写「等 GitHub 检测」，main 合并前确认是绿的。作者开 PR 前自己跑一遍照旧；独立评审、截图和界面走查、EC2 真实数据这几步也照旧，GitHub 不能代替。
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
- A PR merged from a claude.ai Code thread is a code change like any other: it
  needs one review record before merge, or the PR title carries `skip-review`
  and Horizon accepts the risk in writing.
- Every push that changes app code bumps `release.json`; deploy is complete only
  when `/api/version` returns that sha. A fix report answers whether the previous
  round's P2 is related before proposing a new fix.
  The stamped `git_sha` must equal the commit main is deployed from:
  merge feature branches with squash or fast-forward, or have the deploy
  workflow write the sha at build time. A mismatch is a failed deploy check.

## 回流规则（backflow）

1. **按环境引用总部，开工先 pull。**
   - OpenClaw (Mac): `/Users/horizon/Horizon_agent`.
   - Local Claude Code / Codex: the sibling `Horizon_agent` checkout.
   - Cloud session: add the `Horizon_agent` repository to the session.
   - Exception: skills installed in `~/.claude/skills` and `~/.openclaw/` are mirrored copies; edit the HQ copy and sync, never hand-edit the mirror.
2. **先分类。** 只和本项目有关的（业务规则、页面、数据）留在项目文档。换个项目也会遇到的（agent 漏查、流程缺一步、skill 不好用、Horizon 提的做事方式）回流总部。
3. **怎么记。** 子 agent 不开 issue，只在汇报里加一行「通用问题：…」。由 main（小思）在 `Horizon_agent` 开 issue。issue 只当收件箱：一个模板，标题前缀写来源项目，如 `[archbay]`，不建标签。内容四项：发生了什么、证据（PR 或 commit）、应该改哪个文件、建议怎么改。
4. **谁分拣。** 每日 CTO 复盘加一步：看未处理的回流 issue，重复的合并，值得改的开 PR。这要改 `agents/cto.md`（persona 改动，按 §5 审）。
5. **怎么算完。** 一律按 `REGISTRY.md` §5：persona / workflow 改动由 agent-reviewer 审，Horizon 确认后生效。总部 PR 合并后，issue 关联该 PR 再关闭。
6. **保密。** 总部按公开仓库对待：不写密码、密钥、账号名、花费、持仓、用户信息、私有仓库细节，只写抽象后的问题。存量内容按 2026-12-23 清理记录处理。

## Scoring (placeholder)

Horizon will define the formal system. Until then:

- Daily CTO 1–5 per group; Horizon's weekly review is the official evaluation.
- Low-quality output is recorded and visible to the team.
- The daily CTO review notes material misses and rework; no padding.

## Role files

The current model for every configured agent is in `agents/REGISTRY.md` §1
(OpenClaw config). Group/persona mapping is in `agents/REGISTRY.md` §2 and §6.
Do not duplicate model ids here.
