---
name: trading-backtest-data-triage
description: Use when a backtest page shows NOT_LANDED or all symbols FETCH_FAILED after --land: check bars/provenance, reproduce the bad row, force-refresh, verify API.
---

# Triage NOT_LANDED and FETCH_FAILED on a backtest page

The page shows a wrapped data error; the actual reason is in the landing CLI or the provider response. Work on the deploy host and verify from the database outward.

1. Find the real interpreter and run the landing command with stderr captured.
   `ls -ld .venv venv`; use whichever exists. On the StockTrading host: `cd /opt/stocktrading && venv/bin/python scripts/run_strategy_backtest.py --land`.
   Check: output names a concrete error (`ADJ_CLOSE_MISSING`, `No data`, `FETCH_FAILED`), not just the UI hint.

2. Inspect the SQLite store directly.
   `sqlite3 -readonly data/bars.sqlite "select count(*) from bars; select count(*) from provenance; select symbol,min(date),max(date),count(*) from bars group by symbol;"`
   Zero rows means nothing landed; note the last bar date per symbol.

3. If a symbol is rejected for a null close, query the provider for one symbol with the same settings (`auto_adjust=False`, timeout). Flatten MultiIndex columns, then print rows with `Close` or `Adj Close` null and the tail dates. One null bar rejects the whole symbol. Also check yfinance's `end` is exclusive: passing an inclusive end lands through the previous day.

4. Force-refresh every symbol when CLI coverage will not extend.
   `BarRepository(db_path=...).fetch(symbol, start, end_exclusive, force_refresh=True)` for each symbol; choose `end_exclusive` one day after the last complete session. Verify min/max dates and counts moved.
   Check: each symbol returns ok and the last date is the completed session.

5. Verify the API with a real session, using `?refresh=true` first.
   Mint a cookie on the host with the app's own token issuer (`AuthConfig.from_env().issue_token()` on StockTrading) and pass it as `Cookie: trading_session=<token>` without printing it. Call `/api/backtest/strategy?refresh=true`, then the same URL without `refresh`.
   Check: `available: true`, a non-empty payload, and the no-refresh call also succeeds. A per-process cache can keep returning `NOT_LANDED` after the DB was fixed.

6. If the API still reports NOT_LANDED after landing, compare the requested window to provenance coverage. The API defaults its end to market today and allows only a small tolerance (4 days in Hormax); land through the last completed session so the requested end is inside the tolerance.

7. Report the provider row, the landed range, the API result, and the remaining code fix: drop only trailing rows whose Close or Adj Close is null (an interior null must still fail ADJ_CLOSE_MISSING), pass the provider an end date one day past the requested inclusive end, show the host's real interpreter path in the hint, and surface the provider's concrete error code in the API instead of collapsing it to FETCH_FAILED; add a regression test for a trailing null row. The code fix is a normal reviewed change.

## Preferences

- Never reset or change credentials to obtain a session; mint a token or use the authenticated browser.
- Report exact DB counts, min/max dates, and API availability; do not say fixed until both checks pass.
