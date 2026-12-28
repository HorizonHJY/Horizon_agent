# Coding Constitution

> Foundational, non-negotiable coding rules. Do not violate these unless explicitly overridden by Horizon in the current conversation.

## Rule 1: No Hallucinated Code

**Never** generate code, APIs, library functions, config fields, or CLI flags that you are not confident exist in the versions being used.

- If you're unsure about a function signature, an API endpoint, a library API, or a package version — **ask Horizon** before writing code that relies on it.
- Do not invent parameters, methods, or behaviors based on "common patterns" alone.
- When in doubt, prefer to:
  1. Check the project's existing code for patterns
  2. Check documentation or source code
  3. **Ask Horizon** for clarification

**Why:** Horizon explicitly stated "don't guess or hallucinate." Guessing produces broken code that wastes time debugging.

---

## Rule 2: Read Before You Write

Before starting any implementation or change in a directory, **first read the nearest README.md** that documents that module, function, or feature.

- Horizon maintains a pattern of placing `README.md` files both at the project root AND inside individual subdirectories/modules when a feature needs local documentation or design rationale.
- These READMEs serve as the **local design doc, changelog, or specification** for that component.
- Do not assume you understand a module's intent until you've read its README.
- If a directory has no README, check parent directories for context.

**Why:** Avoids misinterpreting the purpose of a module and writing code that doesn't fit Horizon's intent.

---

## Rule 3: Commit Convention (Conventional Commits)

Commits are the record of a change; the CTO writes each project's log from them
(`agents/cto.md` → Daily log). What isn't in the commit doesn't reach the log.

```
<type>(<scope>): <summary>

原因：为什么改；修 bug 写根因
改法：改了什么、怎么改的
验证：跑了什么、结果数字；没验证的写「没验证：…」
决定：选了什么、放弃了什么；Horizon 定的写明是他定的（有才写）
遗留：没做完的、评审留下的 P2（有才写）

<footer>
```

- **Summary line**: ≤ 72 characters, imperative mood
- **Types**: `feat`, `fix`, `refactor`, `docs`, `style`, `test`, `perf`, `ci`, `chore`
- **Scope**: primary module/component affected (short, 1-2 words)
- **Body**: keep the labels above, each at the start of a line, one to three
  sentences each. Every commit that changes behaviour carries 原因, 改法 and 验证.
  Typos, formatting and merge commits need only the summary line. A follow-up
  commit writes only what it adds.
- **Footer**: `Reviewed-by:` / `Unreviewed:`, `Co-Authored-By:` and the project's
  own marks.
- One logical change per commit. A squash merge keeps every commit's body.
- **A PR never edits the project's log file**, in a project whose `CLAUDE.md` says
  the CTO writes it, so parallel PRs no longer conflict there. A PR opened before
  the project took this rule keeps the entry it has and merges as usual. Need to
  know what changed today? Read `git log`.
- A pushed message can't be taken back: no secrets, and in a public repo no
  private-project details.

## Rule 4: Comments — Concise, Supplement with README

- Keep code comments **brief and minimal** (言简意赅)
- Detailed design rationale, architecture decisions, and usage notes go in **README.md** files (local or project-level)
- Only write more comments when the function/module is **complex with many sub-parts**

## Rule 5: Error Handling — Let It Crash

Prefer the **let it crash** approach:

- Don't over-engineer defensive checks for every edge case
- Handle errors at natural boundaries (request handlers, service boundaries)
- Don't pollute business logic with excessive try/except or if-nil checks

## Rule 6: Type Annotations — Optional

Python/TypeScript type annotations are **optional**:

- Use them when it genuinely improves clarity or catches bugs
- Don't require them everywhere

## Rule 7: Testing — Core Functions Must Be Tested

Testing is not universal, but there's a hard rule:

- **Core / bottom-layer functions** — the ones that other functions depend on for correctness — **must have tests**.
- If a function is wrong, it cascades and breaks many things above it → that's the bar.
- Simple CRUD, prototypes, one-off scripts: no tests needed.
- When unsure whether something needs tests, ask Horizon.

## Rule 8: Single Responsibility — Don't Embed Cross-Cutting Concerns in Business-Logic Functions

A function that does one job (a task handler, a job processor, an API endpoint) should only do that job.

- Don't inline unrelated periodic/orchestration concerns — scheduling, interruption handling, unrelated background maintenance — directly into a business-logic function's own loop.
- If a function needs to "also check on other periodic tasks while it runs," that orchestration belongs in a separate layer or the caller, not inside the function itself.
- This applies even when it's convenient to just import the scheduler and call it inline — convenience is not a reason to couple concerns.

**Why:** Horizon flagged this as a repeated mistake he'd already called a halt on once before (see HJ_YYS `fucntions/cgw.py`, which had `InterruptibleScheduler` embedded directly in its challenge loop — cleaned up 2026-08-11). Mixing concerns makes functions harder to reason about, test, and reuse independently of whatever orchestration mechanism happens to wrap them.

## Rule 9: Less Code — Reuse First, One Shared Implementation

Code is a cost, not an output. If 10 clear lines make it work, do not write 100.

- **Search before you write.** If a component, helper, endpoint or style already does the job, use it. If it almost does, extend it with a small option instead of copying it.
- **One implementation per thing.** UI that does the same job on several pages (tab bar, search box, dropdown, dialog, picker) comes from one shared component, so one change reaches every page. Copying its markup or class names into a page is a second implementation.
- **Second use means share it.** When no shared version exists and the same control or logic is needed again, extract one and use it in both places. If the approved plan does not cover the old copy, still build the new use on a shared version and list the old copy in the report as follow-up work; it is not meant to stay.
- **Stop when it works and reads clearly.** No options, layers or wrappers that nothing uses yet. Shorter never means dropping tests, error handling at boundaries, accessibility or readability.
- **Share code, do not tangle modules.** A shared piece takes inputs and reports results; it does not know which page uses it. Same job means the same thing the user does with the same kind of control (switch section, search a list, pick from a dropdown), whatever the data: a search box for groups and one for users are one control. Rule 8 still applies.

**Why:** Horizon, 2026-12-27: 「代码不是越多越好，是越少越好，这是我们的准则之一。同样的代码，如果我们10行的 make it work，就不要放100行」. Horizon has asked for this many times. The same voice message says 「加强代码的耦合性」; we read it as more shared, reused components, not modules that depend on each other's internals (`rules/common/coding-style.md` still asks for low coupling). When every page keeps its own copy, one style change has to be made page by page, and the pages drift apart.

---

*Rules are append-only. Add new ones as needed, keeping the numbering sequential.*
