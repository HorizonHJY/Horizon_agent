# Team Workflow

Owner: Horizon. Adopted 2026-12-06.

Review conclusions and current state: [`AI_TEAM.md`](AI_TEAM.md).

Default pipeline for any non-trivial task. Each stage has its own persona file;
roles are not collapsed into one prompt.

## Pipeline

0. **Intake** — main (小思, DeepSeek). Read the message, restate the goal,
   constraints, and open questions. Do not write code yet.
1. **Requirements review** — Sonnet + `agents/requirements-analyst.md`.
   Turn the request into a testable requirement list and flag ambiguities. Ask
   only questions whose answer changes the implementation, at most five. If
   there are none, say so and end with `READY FOR APPROVAL`; otherwise end with
   `WAITING FOR HORIZON`. When the request touches tables, columns, indexes,
   migrations, retention, or a growing query, include a DB impact section and
   ask `agents/database-reviewer.md` for a read-only snapshot. For any UI
   change, state the page, the exact location, and whether it starts open or
   collapsed; Horizon confirms the placement before work starts.
2. **Approval** — Horizon says 可以执行. Nothing is planned or built before this.
3. **Plan** — Fable 5.1 + `agents/planner.md`. Start with a reuse audit: list the
   existing components, endpoints, and patterns this feature should reuse; a new
   control or table is the last resort. Then file-level plan, risks, test plan,
   review checkpoints. No code. Any schema or migration step needs a read-only
   snapshot and verdict from `agents/database-reviewer.md` first. When the change
   touches both frontend and backend, the plan must first fix the interface
   contract — endpoint, method, request/response schema, error codes, one
   example JSON — and name the single owner of shared files (API client, i18n
   dictionary, type definitions). A plan without the contract does not enter
   implementation.
4. **Implementation** — `agents/implementer.md`. One implementer takes a feature
   from frontend to backend; do not split one feature into a frontend task and a
   backend task. At present the Codex CLI is not logged in, so all implementation
   goes to Opus 5. Once Codex is available, the plan marks each subtask's
   difficulty: hard (auth, money, data, permissions, migrations, concurrency, or
   unclear scope) → Opus 5; clear scope with explicit acceptance criteria → Codex
   (`implementer` persona + `sessions_spawn` model override `openai/gpt-6.1-sol`; id unverified — confirm in gateway before first spawn).
   Large features may be split into independent features and run in parallel, but
   split by feature, never by layer; only the owner named in the plan edits a
   shared file. Small changes (one endpoint + one component) stay with one
   implementer. Implement the approved plan exactly; run build and tests; commit
   on a branch; do not push.
4.5 **Acceptance** — Sonnet + `agents/requirements-analyst.md`, read-only. Check
   the implementation item by item against the requirement list from the
   Requirements review and
   run the 390/1440 smoke checks. Output ACCEPT / REJECT with any missing items;
   does not edit code.
5. **Review** — the reviewer model must differ from the author's model: Opus
   5-written → Fable 5.1; Codex-written → Opus 5, except auth / money / data /
   permissions changes go to Fable. When Fable quota is tight, Opus 5-written
   changes may use Sonnet, but the four sensitive classes still wait for Fable.
   Other authors: Fable-written → Opus 5; Sonnet-written → Fable 5.1.
   In its own visible session + `agents/code-reviewer.md`, isolated context. Review the
   diff against the plan and the original requirements. P1 must be fixed; P2 is
   recorded. Verdict: SHIP / DO-NOT-SHIP. A diff touching models, migrations, or
   raw SQL also goes to `agents/database-reviewer.md`. A diff touching
   `Friends.jsx` chat rendering must be opened at 390 width against a
   conversation that contains a card message, and the reviewer must confirm the
   page renders instead of a blank screen. The reviewer session is spawned by
   main, never by the implementer. An implementer that cannot reach a reviewer
   stops at a branch commit marked unreviewed.
6. **Consolidation** — main. Merge, deploy, verify the live bundle, and report
   commits, tests, reviewer, and remaining P2s. Deploy is done only when the
   run conclusion is success and the live version/API shows the new sha; a
   failed or rolled-back run is reported in the same turn, and any promised
   "I will confirm" is delivered or retracted. Before merging, read the
   implementer's evidence README; any item marked "pending with parent"
   (database-reviewer, real-device check) is resolved or named as skipped in
   the ship report. Before merging, check that this entry's 「评审」 line in
   `Doc/log.md` matches the merge commit's `Reviewed-by:` trailer; a child
   session's "unreviewed" is replaced by the parent with the actual review
   result, or no release is cut.
7. **Daily review** — 21:30, Fable + `agents/cto.md`. Review the day as CTO:
   shipped vs promised, rework, process, technical debt, and a score. If the
   process itself is the problem, propose exact agent-md edits with the reason
   and trade-off; apply them only after Horizon confirms. "No material issues"
   is a valid answer; do not invent problems.
8. **Weekly review** — Horizon's own summary and evaluation of the week. This is
   not an agent job and has no automation.

## Rules

- No implementation before Horizon's explicit approval.
- Every code change passes the review gate before push (reviewer model ≠ author model).
- main does not commit app code itself. A change too small to brief an
  implementer still gets a review before the release step; `scripts/release.mjs`
  refuses to bump when HEAD lacks a `Reviewed-by:` trailer or an explicit
  `Unreviewed: <author model>` trailer.
- Report the author model and the reviewer in the final message.
- Review verdicts and P2 lists are committed to the repo (Doc/fix-shots/<date>-<topic>/verification.md or Horizon_agent/reviews/). A path under /tmp is not a review record.
- Docs-only or typo-only work may skip stages 1–5; say so in the report.
- A new UI control that duplicates an existing pattern (badge picker, modal,
  sheet, row menu) is a design defect, not a feature.
- Keep the requirement list visible; review against it, not only against the diff.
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
- Mobile keyboard, safe-area and viewport changes are held to one real-device
  check on iPhone PWA before the release bump; Chromium emulation is not evidence
  for these behaviors.

## Scoring (placeholder)

Horizon will define the formal system. Until then:

- Daily CTO 1–5 per stage; Horizon's weekly review is the official evaluation.
- Low-quality output is recorded and visible to the team.
- The daily CTO review notes material misses and rework; no padding.

## Role files

| Stage | Persona | Model |
|---|---|---|
| Intake | main | DeepSeek |
| Requirements | `requirements-analyst` | Sonnet 4.6 |
| Plan | `planner` | Fable 5.1 |
| Implement | `implementer` | Opus 5 (Codex per difficulty when available) |
| Acceptance | `requirements-analyst` | Sonnet 4.6 (read-only) |
| Review | `code-reviewer` | model ≠ author (Opus 5 → Fable 5.1; Codex → Opus 5, Fable for auth/money/data/permissions) |
| Daily review (21:30) | `cto` | Fable 5.1 |
