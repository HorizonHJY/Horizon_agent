# 日志从提交写、只由 CTO 写 — 审查（2026-12-27）

- 作者 / 审查：Claude 会话 / Fable（独立会话，只读，按 agent-reviewer；推送检查按 code-reviewer）
- 第一轮：APPROVE WITH CHANGES，2 条 P1；项目那边的推送检查 DO NOT SHIP，1 条 P1
- 第二轮：APPROVE WITH CHANGES，P1 都已解决，只剩 P2 和 Nit；推送检查 SHIP WITH P2

| # | 级别 | 问题 | 处理 |
|---|---|---|---|
| 1 | P1 | 没写已经开着的 PR 怎么办，按新规则它们合并不了 | Rule 3 写明保留已有条目，照常合并 |
| 2 | P1 | 规则没限定项目，会影响还没改过来的项目 | 只对 `CLAUDE.md` 写明日志由 CTO 写的项目生效 |
| 3 | P1 | 推送检查会重查以前推过的提交 | 只查远端还没有的提交，加了测试 |
| 4 | P2 | CTO 的写入范围变大，但没写清 | 写明只能写日志和归档，在自己的分支上，不进 main、不合并 |
| 5 | P2 | `decision-record` 还让人写进日志 | 改成写在提交的「决定」 |
| 6 | P2 | 日志 PR 没合并、squash 丢了正文、发版提交怎么处理 | `agents/cto.md` 已补 |
| 7 | P2 | CTO 只能用 Bash 改大文件，要不要加 Edit | 没加，这是给权限，由 Horizon 定 |
| 8 | Nit | 日期命令、提交类型、几处用词 | 已改 |

没查：CTO 按新步骤实际跑一次；macOS 和 Windows 上的推送检查；StockTrading、Hormax、HJ_YYS、horizon_profile 仓库里的规则。第二轮之后只改了几处用词，按审查给的意见改，没有再审。
