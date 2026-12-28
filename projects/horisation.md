# Arch Bay (Horisation) — Acceptance Record

Applies the general pipeline in `WORKFLOW.md`; the extra gates below are Arch Bay-specific.

- **UI acceptance is the heaviest.** The agent operates the UI tests, checks for regressions in nearby flows, measures 390 and 1440, and sends screenshots to Horizon. Horizon must confirm before production.
- **GitHub checks (2026-12-27).** How to read them: `WORKFLOW.md` Rules.
  - `Frontend tests and build`: `npm test` (unit tests, i18n shadow check, release script tests) and `npm run build`, on every PR.
  - `pytest (Python 3.11)`: the backend tests, on every PR except those that only change docs or `frontend/**`. There it does not run and is not waited for.
  - Neither opens a browser: the route smoke, contrast, 390/1440 screenshots and iPhone items below still need someone to run them.
- **Route and interaction smoke.** Each touched route loads at 390 and 1440 with zero pageerror/console error and a non-empty root; the primary interaction has a smoke test.
- **Contrast and layout.** Text/background contrast is checked; no horizontal overflow or clipped content.
- **Chat card check.** A diff touching `Friends.jsx` chat rendering must be opened at 390 width against a conversation containing a card message; confirm the page renders instead of a blank screen.
- **Evidence (changed 2026-12-24).** Test and acceptance images go in the PR, not in the repo. This overrides the `Doc/fix-shots/` default in `WORKFLOW.md` ⑤ and in the agent files (`frontend-developer`, `frontend-designer`, `frontend-reviewer`, `data-viz`, `requirements-analyst`, `doc-updater`, `taste-reviewer`) for Arch Bay.
  - Screenshots, screen recordings and sample PDFs are not committed to git. Attach them in the PR description or a PR comment, or as a CI artifact. Keep local copies outside the repo.
  - Written results stay in the repo: the result in the commit's 验证 line; measurements and review verdicts in `Doc/fix-shots/<date>-<topic>/verification.md` (text files only). Point to images by PR link. A `/tmp` path is not evidence.
  - Before production, the 390 and 1440 screenshots still go to Horizon, and the release waits for his nod.
  - Images the product itself uses are not affected.
  - If the tools at hand cannot upload an image to the PR, say so in the PR and propose a workable way (a CI artifact, or sending the images to Horizon directly). Do not commit them instead.
  - Old screenshots already in the repo stay for now; no deletion and no history rewrite.
- **Release check.** `release.json` is bumped; deploy is complete only when `/api/version` returns the pushed sha. A failed or rolled-back deploy is reported in the same turn.
- **iPhone PWA.** Mobile keyboard, safe-area and viewport changes are held to one real-device iPhone PWA check before the release bump; Chromium emulation is not evidence.
- **Merge gate.** Read the implementer's evidence README; resolve or name any skipped item; the `Reviewed-by:` line in the PR description must state the actual review result, or no release is cut.
- **Release sha rule.** `release.json` 的 `git_sha` 必须等于 `main` 实际部署的 commit：用 squash 或 fast-forward 合并，或让 deploy workflow 在构建时写入 sha；不一致即为部署检查失败。

