# Agent Roster Review — 2026-12-06

Reviewed by: agent-reviewer (Fable) — scheduled 14:05 after Fable quota reset.
Scope: 15 personas in `/Users/horizon/Horizon_agent/agents/`, REGISTRY.md, rules/common/agents.md.

---

## P1 — 会改变 agent 权限/行为，需先确认

### 1. 评审类 agent 持有 Write/Edit
- **文件/行:** security-reviewer.md:4, database-reviewer.md:4
- **为什么:** agent-reviewer 检查清单第 4 条「reviewer 不得持有 Write/Edit」；REGISTRY §5 规定「auth/money/data 相关的评审与实现不得是同一模型」。security-reviewer 与 database-reviewer 恰恰是审 auth/资金/数据的角色，却同时能改代码——职责不分离，评审即实施。
- **diff:**
  ```diff
  # security-reviewer.md:4
  - tools: ["Read", "Write", "Edit", "Bash", "Grep", "Glob"]
  + tools: ["Read", "Grep", "Glob", "Bash"]
  ```
  ```diff
  # database-reviewer.md:4
  - tools: ["Read", "Write", "Edit", "Bash", "Grep", "Glob"]
  + tools: ["Read", "Grep", "Glob", "Bash"]
  ```
- **收益:** 评审与修复彻底分离，避免同一模型「自己审自己改」。
- **代价:** 修复需再派一个实施 agent(Codex)，多一轮往返；安全/DB 修复速度变慢。

---

## P2 — 质量/一致性

### 2. model 字段与路由策略冲突
- **文件/行:** 13 个 persona 的 frontmatter `model: opus`(line 5)；agent-reviewer.md:5 为 `model: fable`；REGISTRY.md:37–44 路由表里没有 "opus"，而是 Fable/Sonnet/Codex/DeepSeek。
- **为什么:** frontmatter 与实际路由不一致，会误导派发；`fable` 是裸名，非有效 model id(REGISTRY 用的是 `anthropic/claude-fable-5-1`)。
- **建议 diff(先修 agent-reviewer):**
  ```diff
  # agent-reviewer.md:5
  - model: fable
  + model: anthropic/claude-fable-5-1
  ```
- **收益:** 消除歧义，路由可被任何读取 frontmatter 的工具正确理解。
- **代价:** 需逐个决定其余 persona 的 model 归属(review→fable、实现→codex、编辑→sonnet)；若要改，会触及 model tier，须 Horizon 逐条确认。

### 3. rules/common/agents.md 路径错误 + 名单不全
- **文件/行:** rules/common/agents.md:5 (`Located in `~/.claude/agents/``)
- **为什么:** 实际 persona 在 `/Users/horizon/Horizon_agent/agents/`，与 AGENTS.md、REGISTRY 矛盾；且只列了 9 个，缺 python-reviewer、go-reviewer、go-build-resolver、database-reviewer、meeting-secretary-agent、agent-reviewer 共 6 个。
- **diff:**
  ```diff
  # rules/common/agents.md:5
  - Located in `~/.claude/agents/`:
  + Located in `/Users/horizon/Horizon_agent/agents/`:
  ```
  并在表格中补齐缺失的 6 个 agent 行。
- **收益:** 编排规则与实际目录、完整 roster 一致。
- **代价:** 需维护第二份 roster，未来易再漂移(可考虑让 rules 只引用 REGISTRY.md 作为唯一真源)。

### 4. meeting-secretary-agent.md 缺 frontmatter
- **文件/行:** meeting-secretary-agent.md:1(直接以 `# Meeting Secretary Agent — Min` 开头)
- **为什么:** 其余 14 个 persona 均有 name/description/tools/model；它没有，REGISTRY 只能填「per file」，无法按统一规则派发。
- **diff:**
  ```diff
  # meeting-secretary-agent.md 文件开头插入
  + ---
  + name: meeting-secretary-agent
  + description: Meeting minutes/transcript summarizer producing bilingual record, email recap, and personal Chinese notes. Use when capturing or summarizing a meeting.
  + tools: ["Read"]
  + model: deepseek
  + ---
  +
  ```
- **收益:** 与 roster 一致、可统一路由。
- **代价:** 给它定 model/工具需要判断(它是文档任务，无写代码需求，Read 即可)。

### 5. 过期/疑似幻觉的工具引用
- **文件/行:** e2e-runner.md:3,12,24–93(`Vercel Agent Browser` / `agent-browser`)；e2e-runner.md:687(`BASE_URL: https://staging.pmx.trade`)
- **为什么:** `agent-browser` 无对应真实 npm 包/工具；实际可用的是 OpenClaw 的 browser 工具或 Playwright。`pmx.trade` 是旧项目域名，与 Horisation/Arch Bay 不符。
- **diff(举例):** 删除/改写「Primary Tool: Vercel Agent Browser」一节，改为 Playwright 为主；把 `staging.pmx.trade` 换成真实 staging 域名或占位符。
- **收益:** 避免 agent 照一个不存在的工具去执行。
- **代价:** 需确认当前真实的 E2E 工具链与域名。

### 6. 职责重叠
- **文件/行:** code-reviewer.md:34(`## Security Checks (CRITICAL)`)与 security-reviewer.md 整份重叠；go-reviewer.md / python-reviewer.md 与 code-reviewer.md 部分重叠；build-error-resolver.md 与 go-build-resolver.md 部分重叠。
- **为什么:** code-reviewer 内嵌一整套安全清单，与 security-reviewer 产出重复，易双审或漏审。
- **diff:** 把 code-reviewer.md:34–43 的安全清单缩减为一行指向 security-reviewer；语言专属 reviewer 明确「仅语言层，通用问题交给 code-reviewer」。
- **收益:** 单一职责，减少重复上下文。
- **代价:** 通用审查需多派一个 agent，略增编排成本。

---

## Nit

### 7. "Example Project" 占位符散落
- **文件/行:** architect.md、e2e-runner.md、doc-updater.md、security-reviewer.md、database-reviewer.md、build-error-resolver.md、code-reviewer.md 中多处 `Example Project` / `example`。
- **为什么:** 这些内容其实是 Horisation/Arch Bay 的真实架构，标成 "Example" 会误导。
- **diff:** 统一替换为项目真名或删除「Example」。

### 8. meeting-secretary-agent 中英混排
- **文件/行:** meeting-secretary-agent.md 全篇
- **为什么:** agent-reviewer 检查清单第 7 条「指令用英文」；但该 persona 的产出本身要求双语，属有意设计，非违规。
- **diff:** 无需改，仅记录。

### 9. tdd-guide.md 缺 Glob
- **文件/行:** tdd-guide.md:4
- **为什么:** 其他实施类 persona 均含 Glob，它少了。
- **diff:** `tools` 数组补 `"Glob"`。

---

## 推荐顺序

1. **P1-1** 移除 security-reviewer / database-reviewer 的 Write/Edit(改权限，最先)。
2. **P2-2** 修 agent-reviewer 的 `model: fable` → 完整 id，并逐条确认其余 persona 的 model tier。
3. **P2-3** 修 rules/common/agents.md 路径并补齐 roster(或改为引用 REGISTRY)。
4. **P2-4** 给 meeting-secretary-agent 补 frontmatter。
5. **P2-5** 清理过期工具引用(pmx.trade、agent-browser)。
6. **P2-6** 处理职责重叠(code-reviewer 安全段)。
7. **Nit-7/8/9** 顺手收尾。

> 本次仅产出评审与建议 diff，未改动任何 agent md。等待 Horizon 明确确认后再编辑。
