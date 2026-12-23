# Arch Bay (Horisation) — Acceptance Record

Applies the general pipeline in `WORKFLOW.md`; the extra gates below are Arch Bay-specific.

- **UI acceptance is the heaviest.** The agent operates the UI tests, checks for regressions in nearby flows, measures 390 and 1440, and sends screenshots to Horizon. Horizon must confirm before production.
- **Route and interaction smoke.** Each touched route loads at 390 and 1440 with zero pageerror/console error and a non-empty root; the primary interaction has a smoke test.
- **Contrast and layout.** Text/background contrast is checked; no horizontal overflow or clipped content.
- **Chat card check.** A diff touching `Friends.jsx` chat rendering must be opened at 390 width against a conversation containing a card message; confirm the page renders instead of a blank screen.
- **Evidence.** Screenshots and measurements go in `Doc/fix-shots/<date>-<topic>/`; the result goes in `Doc/log.md`. A `/tmp` path is not evidence.
- **Release check.** `release.json` is bumped; deploy is complete only when `/api/version` returns the pushed sha. A failed or rolled-back deploy is reported in the same turn.
- **iPhone PWA.** Mobile keyboard, safe-area and viewport changes are held to one real-device iPhone PWA check before the release bump; Chromium emulation is not evidence.
- **Merge gate.** Read the implementer's evidence README; resolve or name any skipped item; the review line in `Doc/log.md` must match the merge commit's `Reviewed-by:` trailer, or no release is cut.
- **Release sha rule.** `release.json` 的 `git_sha` 必须等于 `main` 实际部署的 commit：用 squash 或 fast-forward 合并，或让 deploy workflow 在构建时写入 sha；不一致即为部署检查失败。

