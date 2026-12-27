# 开发新功能 Checklist（Dev-New-Feature）

> 每次开发一个新功能，Agent（OpenClaw / Claude Code）必须按此表逐项执行。
> 目的：文档永远最新、改动可回滚、不弄崩老功能、自主开发时有据可依。
> 对应用户需求：Horizon 希望 Agent 在授权范围内能"自主开发功能"。

---

## Phase 0 — 明确需求（30 秒）

- [ ] 用一句话说清这个功能解决什么问题（写进提交正文的「原因」）
- [ ] 确认边界：这是独立概念（如群组 vs 好友），还是增强现有功能？
- [ ] 确认这不是重复实现已有功能（先 grep 现有 controller / page）

## Phase 1 — 设计先行（先文档，后代码）

- [ ] 在 `Doc/` 新建或更新设计文档（`Doc/<feature>.md`），至少包含：
  - 数据结构：新增表 / 新增字段（参照 `Doc/data_storage.md` 的表格格式）
  - API 设计：路由、方法、入参出参（参照现有 blueprint 风格）
  - 前端设计：新页面 or 改动哪些组件
- [ ] 数据库：如果是新表，在 `data_storage.md` 追加表定义；如果是新字段，更新原表
- [ ] 在 `Doc/todo.md` 把该功能从 Feature Ideas 移到进行中/完成

## Phase 2 — 后端实现

- [ ] 遵循 `rules/common/coding-style.md` + `rules/python/coding-style.md`
- [ ] 新功能独立成 blueprint（如 `groups_bp`），不塞进别人文件
- [ ] 所有接口加 `@login_required`（`auth_controller.login_required`）
- [ ] 入参校验 + 错误返回（400/404/403 语义正确，`ok: false` + error 字段）
- [ ] 安全：不过度暴露字段；返回前用 `_enrich_user` 之类过滤敏感信息
- [ ] 在 `app.py` 注册 blueprint
- [ ] 数据库改动通过 SQLAlchemy（`market_db.py`），不用裸 SQL

## Phase 3 — 前端实现

- [ ] 遵循 `rules/common/coding-style.md` + `rules/typescript`（如有）
- [ ] 新页面放 `frontend/src/pages/`，路由在 `App.jsx` 注册
- [ ] 复用 `src/api.js` fetch 封装（`credentials: include`）
- [ ] 移动端适配（遵循 `Doc/mobile_ux_principles.md`）
- [ ] 本地构建无报错：`cd frontend && npm run build`

## Phase 4 — 自测

- [ ] 本地起 Flask 跑通核心流程（建组 → 拉人 → 进组 → 群聊）
- [ ] 边界情况：重复拉人、拉不存在用户、非成员操作、越权
- [ ] 有自动化测试的模块（阶段 B 之后）：新增/更新测试并跑绿

## Phase 5 — 提交 & 文档同步

- [ ] 小步提交：一个功能拆成几个语义清晰的 commit
- [ ] 遵循 `rules/common/git-workflow.md`（如 feat/fix 前缀）
- [ ] 提交正文写全原因、改法、验证、遗留（`constitution/coding.md` Rule 3）；项目 `CLAUDE.md` 写明日志由 CTO 写的，不改日志
- [ ] 推送 main 触发 CI 部署（`deploy.yml`）；阶段 B 后 deploy 前先跑测试

## Phase 6 — 验证上线

- [ ] 确认线上可访问（https://horizonyhj.com）
- [ ] 观察日志无异常
- [ ] 更新 `Doc/todo.md` 标记完成

---

## 红线（不可越界）

- 动数据库结构 / 动部署 / 删数据 / 对外发消息 → **必须先问 Horizon**（`MEMORY.md` 边界）
- 内部改动（写代码 / 跑测试 / 更新文档）→ 可自主
- 明文密码等安全问题必须在实现时顺手修，不能留到以后

## 缩写速查

| 阶段 | 一句话 |
|------|--------|
| P0 | 一句话需求 + 边界 |
| P1 | 先写文档再写代码 |
| P2 | 独立 blueprint + 校验 + 安全 |
| P3 | 前端页面 + 移动端 + build |
| P4 | 自测核心流程 + 边界 |
| P5 | 小步提交 + 文档同步 |
| P6 | 上线验证 |

---

## 更新记录

- 2026-08-22 初版（OpenClaw 为 Horizon 创建，Task A）
