# Skill 速查索引

怎么用（为了省 token，按顺序找）：

1. 你的 persona 文件头里 `skills:` 列出的，直接用；没覆盖到的再往下找。
2. 看下面这张表，按「要做的事」找。
3. 表里没有，搜关键词，不要整份读（说明多是英文，中英文都试）：`grep -i "关键词" skills/INDEX.md`；还没有，搜原文：`grep -rli "关键词" skills --include=SKILL.md`。
4. 只打开选中的那一份 `skills/<路径>/SKILL.md`。

| 要做的事 | skill |
|---|---|
| 需求没说清，先问明白 | `grill-requirements` |
| 方案定下来之前先挑刺 | `workflow/grilling` |
| 记录一个技术选择 | `decision-record` |
| 给新项目搭文档 | `project-docs-scaffold` |
| 改代码：只改必要的 | `workflow/ponytail` |
| 查 bug | `engineering/diagnosing-bugs` |
| 先写测试再写代码 | `engineering/tdd` |
| 改 1000 行以上的大文件 | `engineering/safe-large-file-edit` |
| 写 PR 说明 | `workflow/pr` |
| 收工前查还有什么要跟着更新 | `chain-check` |
| 没做完，交给下一个 agent | `workflow/handoff` |
| 从零做新页面 | `design/hallmark` |
| 手机上的控件、输入框出问题 | `design/mobile-form-controls` |
| 中英文切换 | `design/i18n-cn-en-spa` |
| 用 Python 画图表 | `design/data-visualization` |
| 页面白屏 | `ops/debug-blank-page` |
| 当前模型看不了图 | `design/inspect-images` |
| 宣传视频 | `design/remotion-promo-render` |
| Arch Bay 前端验证 | `engineering/horisation-frontend-verify` |
| 只读检查 SQLite 数据 | `ops/sqlite-readonly-audit` |
| 回测数据缺失或没落库 | `ops/trading-backtest-data-triage` |
| 评估别人的交易策略仓库 | `research/review-trading-strategy-repo` |
| 接第三方 API 之前先验证 | `ops/verify-external-api-before-shipping` |
| 用 GitHub Actions 部署 | `ops/github-actions-deploy` |
| 远程服务时好时坏，要重试 | `ops/retry-remote-infra-failures` |
| 服务器内存或磁盘吃紧，或要做备份 | `ops/server-resource-triage` |
| 仓库里发现密钥 | `ops/repo-secret-exposure-triage` |
| 给 OpenClaw 接第三方 MCP server | `ops/connect-mcp-server` |
| OpenClaw 定时或延后跑的任务 | `ops/deferred-agent-job` |
| 查资料、做调研 | `research/research` |
| 写给 agent 看的文档 | `writing/writing-for-agents` |
| 安装新 skill（先问 Horizon） | `ops/install-agent-skill` |

改了 skill 之后怎么更新本页，见 README「Skills」。

<!-- 以下由 tools/skill-index.py 生成，不要手改 -->

## design (23)

- `design/asset-driven-redesign` — Use when the user hands a design brief plus an approved asset pack (characters, portraits) for a site redesign, or asks for a phased cinematic/scroll-driven…
- `design/background-removal` — Use when asked to cut a subject out of a photo or sheet into a transparent PNG. Handles light-on-white art and printed text.
- `design/banner-design` — Design banners for social media, ads, website heroes, creative assets, and print. Multiple art direction options with AI-generated visuals. Actions: design,…
- `design/brand` — Brand voice, visual identity, messaging frameworks, asset management, brand consistency. Activate for branded content, tone of voice, marketing assets, brand…
- `design/data-visualization` — Create effective data visualizations with Python (matplotlib, seaborn, plotly). Use when building charts, choosing the right chart type for a dataset, creating…
- `design/design` — Comprehensive design skill: brand identity, design tokens, UI styling, logo generation (55 styles, Gemini AI), corporate identity program (50 deliverables, CIP…
- `design/design-system` — Token architecture, component specifications, and slide generation. Three-layer tokens (primitive→semantic→component), CSS variables, spacing/typography…
- `design/display-name-taxonomy-ui` — Use when a social UI shows usernames or free-text categories, or archive wording is unclear: display names only, curated slugs, archive-not-delete copy.
- `design/hallmark` — Design skill for websites and new pages that look designed, not generated. Use when the user asks to build or design something new, or names Hallmark. Never…
- `design/i18n-cn-en-spa` — Use when adding a CN/EN switch to a React app: pick Context vs i18next, persist it, migrate each page fully (tabs, filters, sections), guard with key-parity CI.
- `design/inspect-images` — Verify a screenshot, image, or UI preview when the running model cannot see images. Use when read on an image returns "[model does not support images]" or a…
- `design/mobile-form-controls` — Use when a phone control or chat composer misbehaves: pickers, datalist, chips, buttons, iOS keyboard pan, safe-area. Verify at 390 and on the real phone.
- `design/modern-web-audit` — Review a frontend against installed web guidelines (modern-web-guidance or Vercel UI Guidelines): scan, verify, screenshot, rank findings.
- `design/modern-web-guidance` — Search tool for modern web development best practices. MANDATORY: Execute FIRST for all HTML/CSS and clientside JS tasks. Do NOT skip — web APIs evolve rapidly…
- `design/prototype` — Build a throwaway prototype to answer a design question. Use when the user wants to sanity-check whether a state model or logic feels right, or explore what a…
- `design/remotion-promo-render` — Use when asked to produce or re-cut a promo video of a web product from its real pages: capture, still-QA each beat, encode 1080p.
- `design/shadcn` — Manages shadcn components and projects — adding, searching, fixing, debugging, styling, and composing UI, including chat interfaces. Provides project context,…
- `design/share-card-export` — Use when a list must export as a shareable image card: PNG render, mobile Web Share, desktop download, active-only content, time-boxed rendering.
- `design/share-preview-cards` — Shared links unfurl with title, price and photo: crawler-served OG meta plus a per-platform fallback. Use when a link posts as a bare URL.
- `design/slides` — Create strategic HTML presentations with Chart.js, design tokens, responsive layouts, copywriting formulas, and contextual slide strategies.
- `design/ui-styling` — Create beautiful, accessible user interfaces with shadcn/ui components (built on Radix UI + Tailwind), Tailwind CSS utility-first styling, and canvas-based…
- `design/ui-ux-pro-max` — UI/UX design intelligence for web, mobile, and desktop. This skill should be used when designing, building, reviewing, or fixing interfaces, including pages,…
- `design/video-shotcraft` — Create cinematic product videos from frontend projects or webpages with Remotion, real page captures, shot cards, the Ink Press template, beat sync and sound…

## engineering (14)

- `engineering/code-review` — Review the changes since a fixed point (commit, branch, tag, or merge-base) along two axes: Standards (does the code follow this repo's documented coding…
- `engineering/codebase-design` — Shared vocabulary for designing deep modules. Use when the user wants to design or improve a module's interface, find deepening opportunities, decide where a…
- `engineering/diagnosing-bugs` — Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug this", or reports something broken/throwing/failing/slow.
- `engineering/domain-modeling` — Build and sharpen a project's domain model. Use when discussing codebase terminology, writing or editing a GLOSSARY.md, or recording or editing an ADR.
- `engineering/git-guardrails-claude-code` — Set up Claude Code hooks to block dangerous git commands (push, reset --hard, clean, branch -D, etc.) before they execute. Use when user wants to prevent…
- `engineering/horisation-frontend-verify` — Verify a Horisation (Arch Bay) frontend change with a screenshot before pushing, or diagnose a mutation that looks applied but reverts on reload, or triage a…
- `engineering/implement` — Implement a piece of work based on a spec or set of tickets.
- `engineering/implement-spec` — Implement the result of /to-spec and /to-tickets in code.
- `engineering/improve-codebase-architecture` — Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick.
- `engineering/migrate-radix-to-base` — Migrates React projects and components from Radix UI to Base UI. Use when asked to migrate from radix, move to base-ui, convert radix primitives, or switch a…
- `engineering/migrate-to-shoehorn` — Migrate test files from `as` type assertions to @total-typescript/shoehorn. Use when user mentions shoehorn, wants to replace `as` in tests, or needs partial…
- `engineering/safe-large-file-edit` — Use when editing a large file (1000+ lines), when read returns truncated content, or to recover a file truncated by a read→write roundtrip. Targeted-edit…
- `engineering/scaffold-exercises` — Create exercise directory structures with sections, problems, solutions, and explainers that pass linting. Use when user wants to scaffold exercises, create…
- `engineering/tdd` — Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests.

## ops (27)

- `ops/cloudflare-tunnel-launchd` — Use when exposing a local service through an existing Cloudflare Tunnel on macOS: token-file launchd service, connected check, public hostname.
- `ops/configure-agent-fleet` — Use when adding or changing configured OpenClaw agents: per-agent model and tools, channel bindings, spawn allowlists, and a working fleet.
- `ops/connect-mcp-server` — Use when asked to connect a third-party MCP server to OpenClaw: add it over stdio or HTTP, probe it, and confirm its tools load.
- `ops/debug-blank-page` — Use when a page or tab goes blank after a change, tap, or deploy: capture console and network, fix the render error or stale asset hash, prove at two viewports.
- `ops/deep-link-through-auth` — Use when a shared deep link into a private page loses its target after login: carry the destination, return to path+query, and prove it in a browser.
- `ops/deferred-agent-job` — Schedule an agent job for a later time or a repeating schedule (a 03:30 fix, a reminder): cron add with model and explicit delivery, then prove it ran.
- `ops/gateway-model-recovery` — Use when every model call fails or a provider returns 401 and the openclaw tool cannot run. Repairs the model chain in openclaw.json.
- `ops/github-actions-deploy` — Use when authoring or fixing a GitHub Actions CI/CD workflow that deploys to EC2 behind Cloudflare. Captures env scoping across jobs and targeted cache purge.
- `ops/import-third-party-data` — Use when sourcing content from GitHub (word lists, datasets, icons, fonts): check the license, import only permissive material, record the source.
- `ops/install-agent-skill` — Use when asked to install a skill from a GitHub repo or a skills-add URL: installs it non-interactively, then reads and follows it.
- `ops/ios-password-autofill-login` — Use when iPhone never offers the saved password or the site sits behind Basic Auth: ship a form login AutoFill can fill.
- `ops/local-env-secret-entry` — Use when the user will store an API key themselves or a tool is missing an env var: hidden-input Python upsert, stored-value length check, no echo.
- `ops/macos-launchagent-service` — Use when a local macOS service (dashboard, API) must auto-start at login: plist, bootstrap, keepalive restart test, loopback proof.
- `ops/memory-embedding-repair` — Use when memory semantic search returns nothing, or reports Embeddings unavailable / Vector search paused, or warns the embedding provider is down. Diagnoses…
- `ops/nginx-static-serving` — Use when nginx serves static files, a maintenance page, or a SPA build: avoid 403, copy to web root, set asset fallback and cache headers, verify.
- `ops/repo-secret-exposure-triage` — Use when a repo may contain tracked credentials or a committed secret: scan files and history, remove and ignore, list exposed accounts, rotate, verify.
- `ops/retry-remote-infra-failures` — Use when a deploy, push, or action download fails with a server-side error: classify infra vs change, retry once, verify the shipped artifact.
- `ops/run-on-specific-model` — Use when work must run on a named model such as Opus, or a switch reports success while status keeps the old model; run it there and prove which model ran.
- `ops/server-resource-triage` — Use when a Linux host is short on memory or disk or needs backups: measure, add swap, cap journald, prove a restore.
- `ops/share-link-membership` — Use when a share link or typed name should put a record on another account's list (bill, trip, room): membership row, list union, link on hit, prove as…
- `ops/soft-delete-user-records` — Use when a user deletes their own chat, history, or records: deleted_at migration, filtered reads, owner-scoped delete, retention note, prove rows kept.
- `ops/sqlite-readonly-audit` — Use when reviewing a SQLite schema, migration, index, or slow query: read-only snapshot, WAL-safe open, EXPLAIN-only gate, and table-rebuild checks.
- `ops/trading-backtest-data-triage` — Use when a backtest page shows NOT_LANDED or all symbols FETCH_FAILED after --land: check bars/provenance, reproduce the bad row, force-refresh, verify API.
- `ops/verify-external-api-before-shipping` — Use when shipping a vendor API (AI model, payment, SMS, OCR). A build pass does not prove the endpoint or model name exists; one real call does.
- `ops/web-pdf-export` — Use when a page or list must export as a fixed-template A4 PDF: print CSS, browser save-as-PDF, then Playwright page.pdf verification.
- `ops/web-push-pwa` — Use when adding PWA push/badges, fixing a home-screen icon fallback, or when an installed app keeps an old build after a deploy. Produces VAPID keys, subscribe…
- `ops/whatsapp-login-rate-limit` — Use on WhatsApp 428/Connection Failure or a relinked account stuck stopped: inspect, no retry loops, cooldown, restart to reload, rescan on pairing failure.

## research (3)

- `research/research` — Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. Use when the user wants a topic researched,…
- `research/review-trading-strategy-repo` — Use when asked to evaluate a GitHub trading strategy, Pine Script, or bot repo: locate, clone, audit logic and backtest assumptions, report findings.
- `research/tradingagents-stock-analysis` — Use when asked to analyze stock tickers (e.g. TSLA, NVDA): run the TradingAgents CLI with the local DeepSeek key and report ratings with data limits.

## team (13)

- `backend-patterns` — Backend architecture patterns, API design, database optimization, and server-side best practices for Node.js, Express, and Next.js API routes.
- `chain-check` — Use this skill before calling any non-trivial change finished — it catches the derived artifacts that go stale when code changes: changelogs, decision logs,…
- `coding-standards` — Universal coding standards, best practices, and patterns for TypeScript, JavaScript, React, and Node.js development.
- `decision-record` — Use this skill when a technical choice gets made that someone will later wonder about — library or framework selection, architecture boundaries, data model…
- `frontend-patterns` — Frontend development patterns for React, Next.js, state management, performance optimization, and UI best practices.
- `grill-requirements` — Grill the requester until a feature request is fully decided, before any plan or code. Triggers: '需求评审', '问清楚需求', '这个需求还有什么没定', '帮我把需求定下来', 'new feature…
- `iterative-retrieval` — Pattern for progressively refining context retrieval to solve the subagent context problem
- `project-docs-scaffold` — Use this skill whenever a new project or repo is being started and needs its documentation foundation laid down — before or alongside the first code. Triggers…
- `python-patterns` — Pythonic idioms, PEP 8 standards, type hints, and best practices for building robust, efficient, and maintainable Python applications.
- `python-testing` — Python testing strategies using pytest, TDD methodology, fixtures, mocking, parametrization, and coverage requirements.
- `strategic-compact` — Suggests manual context compaction at logical intervals to preserve context through task phases rather than arbitrary auto-compaction.
- `tdd-workflow` — Use this skill when writing new features, fixing bugs, or refactoring code. Enforces test-driven development with 80%+ coverage including unit, integration,…
- `verification-loop` — A comprehensive verification system for Claude Code sessions.

## tools (4)

- `tools/browser-use` — Direct browser control via CDP for web interaction: automation, scraping, testing, screenshots, and site/app work. Also covers hosted cloud browsers for AI…
- `tools/naive-utc-timestamp-display` — Use when a relative time shows 'in N hours' or a date is off by a timezone: offset-less SQLite UTC timestamps parsed as local time.
- `tools/setup-matt-pocock-skills` — Configure this repo for the engineering skills: set up its issue tracker, triage label vocabulary, and domain doc layout. Run once before first use of the…
- `tools/setup-ts-deep-modules` — Wire dependency-cruiser into a TypeScript repo so each package is a deep module, with implementation hidden in subfolders and reachable only through its…

## workflow (32)

- `workflow/architect-implementer-loop` — Use when routing a feature through requirements, plan, implementation, acceptance, and author-different review to ship; covers the 21:30 CTO review.
- `workflow/ask-matt` — Ask which skill or flow fits your situation. A router over the skills in this repo.
- `workflow/audit-agent-skills` — Use when asked to review installed skills, check Agent Skills spec compliance, or clean duplicate installs: audits frontmatter, folder names, body size and…
- `workflow/blind-two-sided-reviews` — Use when two parties review each other after a deal and rewards or XP are attached: schema, blind reveal, API redaction, exactly-once payout.
- `workflow/claude-handoff` — Hand the current conversation off to a fresh background agent that picks up the work immediately.
- `workflow/daily-stable-feature` — Use when a page needs a card that stays the same for one user all day without a model call per visit: hash pick, cache row, fallback.
- `workflow/ea` — Your executive assistant: hand it anything, it remembers what it learns, and you never manage its context.
- `workflow/grill-me` — A relentless interview to sharpen a plan or design.
- `workflow/grill-with-docs` — A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go.
- `workflow/grilling` — Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases.
- `workflow/handoff` — Compact the current conversation into a handoff document for another agent to pick up.
- `workflow/i-have-adhd` — Shape output for a reader with ADHD: lead with the next action, number multi-step work, restate state across turns, suppress tangents, give specific time…
- `workflow/loop-me` — Grill me about specs for the workflows I want to build, within this workspace.
- `workflow/oil-delegate` — 把边界清楚的单次任务委托给 Claude Code（cc）、WorkBuddy（wb）、Antigravity（agy）、Codex、OpenCode、DeepSeek Harness（dsh）、Grok Build（grok）或 Kimi…
- `workflow/ponytail` — Lazy senior dev mode: the smallest change that fully solves the task, and a reply a busy human understands in one read. Use on any coding task (writing,…
- `workflow/ponytail-audit` — Quality audit of a whole repo: bugs, security holes, what breaks under real load, risky code without tests, slow paths, and what to delete, merge or split.…
- `workflow/ponytail-debt` — List every `shortcut:` comment (and older `ponytail:` ones) as a debt ledger. One-shot report, changes nothing. Use for "ponytail debt", "what did ponytail…
- `workflow/ponytail-gain` — Show ponytail's measured savings (code, cost, speed) from the benchmark. One-shot display. Use for /ponytail-gain, "what does ponytail save", "ponytail impact".
- `workflow/ponytail-help` — Quick reference for ponytail levels, skills and commands. One-shot display. Use for /ponytail-help, "ponytail help", "how do I use ponytail".
- `workflow/ponytail-review` — Quality review of a change: is the logic right, is it safe, does it hold under real load, is risky code tested, is it fast enough, and is every line needed.…
- `workflow/pr` — Use when writing a PR body.
- `workflow/retro` — Conduct a retrospective on a coding session.
- `workflow/software-factory` — Shared language for designing a software factory: the tasks it runs and the services it plugs into.
- `workflow/teach` — Teach the user a new skill or concept, within this workspace.
- `workflow/to-questionnaire` — Turn a decision you can't fully answer into a questionnaire for someone else to fill in.
- `workflow/to-spec` — Turn the current conversation into a spec and publish it to the project issue tracker: no interview, just synthesis of what you've already discussed.
- `workflow/to-tickets` — Break a plan, spec, or the current conversation into a set of tracer-bullet tickets, each declaring its blocking edges, published to the configured tracker…
- `workflow/triage` — Move issues and external PRs through a state machine of triage roles, categorise, verify, grill if needed, and write agent-ready briefs.
- `workflow/voice-brief-delivery` — Use when asked for a voice note, spoken brief, or audio summary; produces a WhatsApp OGG voice note via configured TTS or local macOS say+ffmpeg.
- `workflow/wait-what` — Stop. That last message did not land: re-pitch it.
- `workflow/wayfinder` — Plan a huge chunk of work (more than one agent session can hold) as a shared map of decision tickets on your issue tracker, and resolve them one at a time…
- `workflow/wizard` — Generate an interactive bash wizard that walks a human through steps only they can perform. Use when provisioning infrastructure, setting up credentials or CI…

## writing (6)

- `writing/hindsight-docs` — Complete Hindsight documentation for AI agents. Use this to learn about Hindsight architecture, APIs, configuration, and best practices.
- `writing/perfect-docs` — The target state for a library's documentation site: quick starts, Learn, Guides and Reference, one home per fact, concepts taught in learning-graph order,…
- `writing/writing-beats` — Writing, exploit; assemble raw material into a journey of beats, grounding each term before a beat leans on it.
- `writing/writing-for-agents` — Writing documents for agents. Use when creating or editing skills, or modifying AGENTS.md or CLAUDE.md.
- `writing/writing-fragments` — Writing, explore: mine raw fragments, no structure yet.
- `writing/writing-shape` — Writing, exploit: shape raw material into an article, paragraph by paragraph.
