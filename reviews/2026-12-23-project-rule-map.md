# 2026-12-23 — Project rule classification (initial pass)

Legend: **P** = project-specific (stays in the project); **G** = generic and already in Horizon_agent (delete/link); **N** = generic but not yet in HQ (move after Horizon confirms); **C** = conflict or unsure (listed for Horizon).

| Project | P — project-specific | G — generic already in HQ | N — generic, propose moving | C — conflict / unsure |
|---|---|---|---|---|
| Horisation (Arch Bay) | Project pages/data/business rules; project localization; project acceptance record | Review gate, model routing, release rules, acceptance gates from `WORKFLOW.md` / `REGISTRY.md` | General development habits in the project constitution (reuse existing code; archive before delete) — needs precise check | Project dev workflow has a model-division/review section that overlaps the HQ workflow; do not choose a side here |
| StockTrading | Domain-specific rules; result-based acceptance; data-landing acceptance; project entry reference | Review gate, model routing, general coding/security rules, release gates | None identified in this pass | Project-specific data-landing rule must stay aligned with the general deploy rule |
| Hormax | Domain-specific methodology; reproducible-result requirement | Review gate, model routing, general coding/security rules | None identified in this pass | None identified |
| HJ_YYS | Project-specific UI/runtime constraints; task input format; gameplay acceptance criteria; self-acceptance rule | Review gate, model routing, general coding/security rules | None identified in this pass | Self-acceptance exception is documented in `projects/hj_yys.md`; keep an eye on the general Horizon confirmation rule |
| horizon_profile | Project dev startup; pure-frontend; profile data privacy | Review gate, model routing, general coding/security rules | None identified in this pass | None identified |

Next pass: read each project entry file and development docs line-by-line; move the **N** rows only after Horizon confirms, and record every link replacement.
