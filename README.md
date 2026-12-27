# Horizon_agent

HQ for Horizon's agent team: agent definitions, skills, workflow, and project acceptance records. Project repos (Arch Bay/Horisation, StockTrading, Hormax, HJ_YYS, horizon_profile) use this repo; they do not carry their own copies of the workflow.

## 从这里开始（Read first）

Horizon 派活时可能只说一句「去读 Horizon_agent 的 README」。临时加入的 agent 也从这里读起。

**每次都读：**

1. 先把本仓库 pull 到最新，再读本页，重点是下面的 Bottom lines。
2. `constitution/collaboration.md` — 接了活怎么做：先找团队里的 agent 和 skill，开工前说一声，做完留记录。
3. 你要动的项目：它仓库里的入口文件（`CLAUDE.md` 或 `AGENTS.md`），和这里的 `projects/<项目>.md`。项目仓库和本仓库在同一个 GitHub 账号下，没有权限就问 Horizon。

**用到才读：**

| 你要做的事 | 读 |
|---|---|
| 找合适的 agent | `agents/REGISTRY.md` §2 |
| 找合适的 skill | `skills/INDEX.md` |
| 写需求或计划、改代码、审查、验收、提 PR、上线 | `WORKFLOW.md`；改代码再加 `constitution/coding.md` |
| 改接口 / 加依赖 / 写日志 | `constitution/api.md` / `dependencies.md` / `logging.md` |
| 改前端画面 | `agents/lessons/frontend.md` |
| 选模型、派子 agent | `agents/REGISTRY.md` §1、§3、§4 |
| 改 agent、规矩或流程 | `agents/REGISTRY.md` §5 |
| 每日复盘 | `agents/cto.md` |

通用规矩只在总部写；项目入口只写项目特有的事（怎么跑、结构、验收和上线方式、项目约定）。不要要求新 agent 再读一份项目里的通用流程副本。

## Teams and groups

1. **Intake** — main restates the goal, constraints and open questions.
2. **① 需求组 (Requirements)** — turn the request into a testable requirement list.
3. **② 计划组 (Plan)** — file plan, interface contract, risks, QA dry run. Plans are archived in each project repo at `Doc/plans/<date>-<topic>.md`.
4. **③ 开发组 (Development)** — implement the approved plan; commit on a branch, do not push.
5. **④ 测试组 (Code review)** — independent review; reviewer model must differ from the author.
6. **⑤ QA 组 (Acceptance)** — agent self-acceptance first; screenshots go to Horizon; production waits for his nod.
7. **⑥ 部署组 (Release)** — doc check, merge, deploy, verify.
Daily CTO review runs at 21:30 (Fable 5.1).

## Bottom lines

- No implementation before Horizon's approval.
- Reviewer ≠ author model.
- Persona/roster changes need `agent-reviewer` review and Horizon confirmation.
- This is a public repo: no passwords, keys, account names, cost details, holdings or user data. Abstract private-project details.
- Skills live in `skills/` here. Mirrors in `~/.claude/skills` and `~/.openclaw/` are synced, not edited by hand.
- General issues from any project come back through the **backflow** section in `WORKFLOW.md`; use the issue template in `.github/ISSUE_TEMPLATE/`.

## Project acceptance records

- `projects/horisation.md` — Arch Bay (Horisation)
- `projects/stocktrading.md` — StockTrading
- `projects/hormax.md` — Hormax
- `projects/hj_yys.md` — HJ_YYS scripts
- `projects/horizon_profile.md` — Horizon Profile

## 文档分层（v2）

- **总部层（Horizon_agent）：** 通用流程（`WORKFLOW.md`）、通用编码规矩（`constitution/`、`rules/`）、回流规则、模型和角色。
- **项目层：** 入口文件固定开头「先读总部」，下列只写本项目特有内容。
- 一条规矩只写在一个地方；项目文档里与总部冲突的，不在项目里自行选边，提交 Horizon 决定。

See `reviews/2026-12-23-project-rule-map.md` for the initial project rule classification (project-specific vs generic/HQ).

## Skills

Skill folders are below `skills/`; each has a `SKILL.md` with a frontmatter `description`. `agents.horizonyhj.com` scans them for the Skills view.

- Which agent uses which skill is declared in one place: the `skills:` list in each `agents/<name>.md` frontmatter, holding directory paths relative to `skills/` (for example `design/data-visualization`). An entry that matches no skill folder fails `dashboard/test_serve.py`.
- `skills/installed.json` lists the third-party skills vendored from `~/.agents/skills`. They are edited upstream and re-synced here; the dashboard shows their intro and never serves their `SKILL.md`.
- `skills/INDEX.md` is the quick index agents scan to pick a skill. After adding, removing or renaming one, or changing its description, run `python3 tools/skill-index.py` and commit the result with it.
