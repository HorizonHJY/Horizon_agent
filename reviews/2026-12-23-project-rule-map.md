# 2026-12-23 — Project rule classification (initial pass)

Legend: **P** = project-specific (stays in the project); **G** = generic and already in Horizon_agent (delete/link); **N** = generic but not yet in HQ (move after Horizon confirms); **C** = conflict or unsure (listed for Horizon).

| Project | P — project-specific | G — generic already in HQ | N — generic, propose moving | C — conflict / unsure |
|---|---|---|---|---|
| Horisation (Arch Bay) | Pages/data/business rules; i18n; Arch Bay acceptance record (UI self-test, 390/1440, `Friends.jsx`, iPhone PWA, `/api/version`, screenshots) | Review gate, model routing, release rules and acceptance gates from `WORKFLOW.md` / `REGISTRY.md` | `CLAUDE.md` 开发宪法: “不重复造轮子”; “先归档再删” (look general — needs precise text check) | `Doc/dev_workflow.md` model division / pre-commit review overlaps `WORKFLOW.md`; current routing text may conflict with actual usage. **Do not choose a side here.** |
| StockTrading | Strategy/backtest rules; factor logic and Horizon personal result review; data-landing acceptance; deploy check; `docs/QUICK_REF.md` entry | Review gate, model routing, general coding/security rules, release gates | None identified in this pass | Data-landing rule is project-specific but must stay aligned with WORKFLOW's general deploy rule. |
| Hormax | Factor/indicator/backtest methodology; domain data; reproducible-result requirement | Review gate, model routing, general coding/security rules | None identified in this pass | None identified. |
| HJ_YYS | Tkinter-only UI; `task_json`; gameplay/entry/exit/completion criteria; self-acceptance rule | Review gate, model routing, general coding/security rules | None identified in this pass | Self-acceptance exception is documented in `projects/hj_yys.md`; keep an eye on the general Horizon confirmation rule. |
| horizon_profile | Astro dev server (`astro dev --background`); pure-frontend; profile data privacy | Review gate, model routing, general coding/security rules | None identified in this pass | None identified. |

Next pass: read each project entry file and development docs line-by-line; move the **N** rows only after Horizon confirms, and record every link replacement.
