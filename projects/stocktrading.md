# StockTrading — Acceptance Record

- Applies the general pipeline in `WORKFLOW.md`.
- **Functional result review.** Features are judged by the numbers they produce: factor logic and indicators are reviewed personally by Horizon.
- **Tests before acceptance.** Run the project test suite and the feature's result checks; attach the actual output to the PR/QA record.
- **Data landing changes.** Any change touching data landing or deployment must be run from scratch on EC2 with real data, including `--land`, and the real output must be pasted to Horizon before release.
- **Deploy check.** Follow the repository's deploy and `/api/version` check; report a failed or rolled-back deploy in the same turn.
- **Release sha rule.** `release.json` 的 `git_sha` 必须等于 `main` 实际部署的 commit：用 squash 或 fast-forward 合并，或让 deploy workflow 在构建时写入 sha；不一致即为部署检查失败。

