# Restore one part of a recent UI change

Trigger: the owner wants one piece of a shipped or merged redesign put back to how it was before, while the rest of that redesign stays.

1. Fix the scope before touching code. Name the exact blocks to restore and the ones to keep, and read the commit that introduced the change (`git log --oneline -- <file>`). A later theme or layout commit may have changed the same files; compare the current tree, not only the original diff.
2. Isolate what that commit changed in the affected files:

```sh
git diff <change>^ <change> -- frontend/src/pages/Home.jsx frontend/src/components/WeatherCard.jsx frontend/src/index.css frontend/src/i18n/en.js frontend/src/i18n/zh.js
```

Never `git revert <change>`: it undoes every hunk in that commit, including changes the owner asked to keep. Take the wanted file version from the pre-change blob instead (`git show <old_sha>:frontend/src/components/WeatherCard.jsx > frontend/src/components/WeatherCard.jsx`) and copy back only the removed CSS blocks and i18n keys.
3. Keep later work: leave green-theme tokens, market changes and later test fixes in place. An old hardcoded accent colour (#6b9cdb) is re-expressed with the current token (`var(--accent-text)`), never restored literally. Drop CSS that existed only for the removed layout, and never restore a mobile `.home-stack` `order` hack when the required order can be a single DOM order at every width.
4. Rebuild the requested DOM order explicitly (for example weather card → shelf → Quick Access → member cards) in one component tree; do not rely on CSS `order`.
5. Update the tests that asserted the removed variant: geometric order assertions (`heroBottom <= railTop`, `railBottom <= quickTop`, `quickBottom <= belowTop`) with a fixture that renders the last block (a mock poll card), plus the i18n checks for both headings. Do not delete the test.
6. Verify: `npm test`, `npm run build`, route smoke `--only /home`, `node tests/home-rail-placement-check.mjs`, `node tests/home-i18n-check.mjs`, `node tests/home-i18n-verify.mjs`. Run them in the worktree with `frontend/node_modules` symlinked to the main checkout's `node_modules` (or `npm ci`).
7. Screenshot the four states the owner asked for (390/1440 × light/dark × guest/member) into `Doc/fix-shots/<date>-<topic>/` and keep `report.json` beside them. A 390 phone can have the shelf below the first fold after a big card is restored; record that as the expected trade-off instead of silently shrinking the card.
8. Before opening the PR, update `Doc/log.md` under `### Latest Summary` and the five `## 0. Current Status` lines. When the prior merge shipped without a log entry or release bump, record that gap and the live `/api/version` value truthfully; do not claim the candidate version is deployed. `release.json` gets the next version with `git_sha` of the code commit in its own commit (it cannot contain its own hash), and is restamped with the real deploy sha/time at deploy.
9. If `scripts/release.mjs` refuses the bump because HEAD has no review trailer, use `Unreviewed: <author model> — review pending` on the branch commit, then note in the log that the post-review state replaces it; the actual merge commit must carry `Reviewed-by: <reviewer> — <verdict>`.
10. Open the PR (`gh pr create --base main --head <branch> --body-file <file>`) and send the owner one phone and one desktop screenshot before asking to merge; do not merge or bump the live version yourself.
