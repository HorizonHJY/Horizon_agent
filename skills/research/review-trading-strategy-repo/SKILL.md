---
name: review-trading-strategy-repo
description: Use when asked to evaluate a GitHub trading strategy, Pine Script, or bot repo: locate, clone, audit logic and backtest assumptions, report findings.
---

# Review a trading strategy repo

Trigger: Horizon names a strategy or project loosely (spoken name, no URL) and asks to look at it, e.g. "rsi 2 stocking trading strategy pinescript 你去帮我看下这个项目". Output is a code-level review in chat, not a trade idea.

## Steps

1. Locate the repo when only a name is given.
   ```sh
   gh search repos "rsi 2 strategy" --limit 8 --json fullName,description,stargazersCount,url \
     --jq '.[] | "\(.stargazersCount) \(.fullName) — \(.description // "")"'
   ```
   Long quoted phrases and phrases with parentheses or extra words return `[]`; retry with the short distinctive token (`rsi2`, `rsi 2 strategy`, `connors rsi pine`) and pick the repo whose name matches the user's words. Confirm by opening it before reviewing.

2. Clone to a temp dir and take inventory.
   ```sh
   rm -rf /tmp/<short-name> && git clone -q --depth 1 <url> /tmp/<short-name>
   cd /tmp/<short-name> && ls -la && wc -l * 2>/dev/null | tail -20 \
     && git log -1 --format='%h %ad %s' --date=short
   ```
   Small strategy repos are usually one script + README + screenshots; read every line of the script, not just the README.

3. Read the README's claimed rules, then verify each against the code. Treat README claims, star count and screenshots as claims, not evidence; screenshots with no date range or single tickers are cherry-pick risk.

4. Audit the script against this checklist (Pine Script v5 first, same rules apply to Python backtests):
   - Position state: a hand-kept flag (`var int positionState`) instead of the real position (`strategy.position_size == 0`) desyncs after reload, manual close, rejected order, or partial fill. Report as a defect.
   - Same-bar ordering: check whether the state is updated before the opposite condition is evaluated in the same bar; if so entry and exit can both fire on one signal bar.
   - Exit rules: absence of stop loss, time stop, or max holding period means drawdowns can run unbounded; note it.
   - `strategy()` declaration: default commission/slippage is zero and default order size is 1 unit. No `commission_type`/`slippage`/qty settings means the profit curve is optimistic and not comparable to an account.
   - Lookahead: signals evaluated on bar close must fill at the next open; check the order calls use no same-bar closed values for execution.
   - Overfit and validation: count free parameters, look for out-of-sample or walk-forward evidence, missing license/tests.
   - Code-to-README mismatches and cosmetic bugs (hard-coded plot titles, unused inputs).

5. Report in Chinese with WhatsApp-safe bullet lists (no markdown tables):
   - Repo identity: full name, stars, last commit date, file count and lines, and whether it derives from another repo.
   - What the strategy does: 3-4 bullets of the actual entry/exit/filter rules with parameter defaults.
   - Problems, ordered by severity, citing file or function and line where possible; explain the failure mode in one clause each, no generic warnings.
   - What is sound (keep it to 1-2 bullets, only real strengths such as no lookahead, few parameters).
   - Verdict: what kind of project it is (teaching/demo vs production-ready) and the minimal fixes needed.
   - Close with an offer to patch a version if useful; do not add an investment-advice disclaimer or risk warning — Horizon has said he takes the risk himself and does not want the disclaimer repeated.