# Team Workflow

Owner: Horizon. Adopted 2026-12-06.

Default pipeline for any non-trivial task. Each stage has its own persona file;
roles are not collapsed into one prompt.

## Pipeline

0. **Intake** — main (小思, DeepSeek). Read the message, restate the goal,
   constraints, and open questions. Do not write code yet.
1. **Requirements review** — Sonnet + `agents/requirements-analyst.md`.
   Turn the request into a testable requirement list and flag ambiguities. Ask
   only questions whose answer changes the implementation, at most five. If
   there are none, say so and end with `READY FOR APPROVAL`; otherwise end with
   `WAITING FOR HORIZON`.
2. **Approval** — Horizon says 可以执行. Nothing is planned or built before this.
3. **Plan** — Sonnet + `agents/planner.md`. File-level plan, risks, test plan,
   review checkpoints. No code.
4. **Implementation** — Codex + `agents/implementer.md`. Implement the approved
   plan exactly; run build and tests; commit on a branch; do not push.
5. **Review** — Sonnet + `agents/code-reviewer.md`, isolated context. Review the
   diff against the plan and the original requirements. P1 must be fixed; P2 is
   recorded. Verdict: SHIP / DO-NOT-SHIP.
6. **Consolidation** — main. Merge, deploy, verify the live bundle, and report
   commits, tests, reviewer, and remaining P2s.
7. **Weekly review** — Sunday 21:00, Fable + `agents/cto.md`. Review the week
   as CTO: shipped vs promised, rework, process, technical debt, and a score.
   "No material issues" is a valid answer; do not invent problems.

## Rules

- No implementation before Horizon's explicit approval.
- Every code change passes the Sonnet review gate before push.
- Report the author model and the reviewer in the final message.
- Docs-only or typo-only work may skip stages 1–5; say so in the report.
- Keep the requirement list visible; review against it, not only against the diff.

## Scoring (placeholder)

Horizon will define the formal system. Until then:

- Weekly review, 1–5 per stage: requirements, plan, implementation, review.
- Low-quality output is recorded and visible to the team.
- The weekly CTO review notes material misses and rework; no padding.

## Role files

| Stage | Persona | Model |
|---|---|---|
| Intake | main | DeepSeek |
| Requirements | `requirements-analyst` | Sonnet 4.6 |
| Plan | `planner` | Sonnet 4.6 |
| Implement | `implementer` | GPT-6 Astra (Codex) |
| Review | `code-reviewer` | Sonnet 4.6 |
| Weekly review (Sun 21:00) | `cto` | Fable 5.1 |
