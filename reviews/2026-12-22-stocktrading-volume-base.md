# 2026-12-22 — StockTrading volume base + box trailing stop

- Repo: `HorizonHJY/StockTrading`
- PR: #3 (`feat/volume-base-strategy`)
- Author: Opus 5 (`claude-opus-4-7`)
- Reviewer: Fable 5.1 (`claude-fable-5-1`), read-only
- First review: `a59ef8c..0b7e4b0` — **DO-NOT-SHIP** (2 P1)
- Final review: `0b7e4b0..7907ec9` — **SHIP**
- Merge: `bda2570`

## P1 (fixed in `7907ec9`)

1. **Offline window expires after about a week.** `strategy_backtest.py:687` and
   `:902` used `resolve_window` with `end = today`; once today passed the
   provenance coverage, Hormax returned `FETCH_FAILED` and every symbol showed
   `NOT_LANDED`. Fixed by deriving the offline range from landed provenance and
   labelling the data cutoff.
2. **Standalone TP scan included the holdout.** `strategy_backtest.py:1040`
   ran all four TP levels over the full envelope, including the final 252
   holdout bars. Fixed by slicing TP scans to the walk-forward test segments
   only.

## P2 (recorded, not blocking)

- `/api/version` was not in `auth.py:50` `_EXEMPT_PATHS`; with `TRADING_AUTH_*`
  enabled the documented bare `curl` returned 401. The deploy health probe did
  not call `/api/version`.
- Home page omitted the R-08 `volume_box` subset win-rate/average-return row
  (payload and CLI had it; `backtestData.js:186` did not).
- The benchmark-overlap note was only in DOMAIN D-43; `CONVENTIONS["benchmark"]`
  and the page did not say it.
- `cached_strategy_report` cache key (`:799`) omitted engine parameters and
  `db_path`, so YAML slippage/capital edits could show stale values for 10 min.
- `load_strategy_settings` did not validate that `scan` entries were in the
  R-02 allowed set (`config/backtest.py:598`).
- Signal research counted tail-truncated trades as sells (`:572`), inflating
  `n_points` (example 89 vs 88 testable).
- `tests/test_run_strategy_backtest_cli.py:326` read real config and
  `data/bars.sqlite`; a clean checkout created the DB. It should use temporary
  `--db`/`--universe` paths.
- `Backtest.jsx` was 608 lines, over the 400-line guideline; research/scan/detail
  could be split out.
- Docs nits: `docs/DOMAIN.md:742` typo 「氿用」→「沿用」; CHANGELOG said +28
  style lines but diff was +34; `$10000.0` was not formatted.
- D-43 could note the benchmark uses open[e]→close[e+N-1] while the strategy
  holds open→open, a one-overnight difference that is acceptable after rounding.
- R-23 ("still dark under light preference") had no evidence; `styles.css:41`
  uses `color-scheme: dark` with no light variables. Low risk, recorded as
  unverified.
- The deploy/README §5 note about one-time `--land` needed to say the offline
  window is provenance-derived rather than silently expiring.

## Notes

The first review's two P1s were re-reviewed on `7907ec9` with real
`data/bars.sqlite`; branch reverified and merged. P2 list remains for TODO
triage.
