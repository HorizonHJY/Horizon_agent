---
name: tradingagents-stock-analysis
description: Use when asked to analyze stock tickers (e.g. TSLA, NVDA): run the TradingAgents CLI with the local DeepSeek key and report ratings with data limits.
---

# TradingAgents stock analysis

Trigger: Horizon names tickers and asks for analysis (e.g. 「分析 bilibili tsla google nvda lulu」). Produce a per-ticker rating, thesis, risks, and note the data boundary; this is not a trade recommendation.

## Steps

1. Install or verify the CLI. TauricResearch/TradingAgents v1.0.3 is a Node CLI published as `@tauric/tradingagents`:

```sh
which tradingagents || npm i -g @tauric/tradingagents
tradingagents --version
```

Config lives in `~/.tauric/tradingagents/` (settings, keys, sessions). Old Python-era logs in `~/.tradingagents/` are stale and do not belong to this CLI.

2. Load the local keys into the shell and turn off sync/update checks:

```sh
set -a; . /Users/horizon/.config/tradingagents.env; set +a
export TRADINGAGENTS_NO_UPDATE_CHECK=1 TRADINGAGENTS_SYNC=off
```

The file holds `DEEPSEEK_API_KEY` and `FRED_API_KEY`. If `DEEPSEEK_API_KEY` is absent or `***`, use the `local-env-secret-entry` skill before proceeding. OpenClaw exec runs `zsh -f` without `~/.zshrc`, and exported variables do not carry between exec calls: put this source line in every command that runs `tradingagents`. A `No model is set yet` error means the key was not exported in that shell.

3. Smoke-test with one cheap question before the full runs (about 2 s):

```sh
tradingagents --model deepseek/deepseek-v4-pro -p "Answer in ONE short sentence, no tools: what is NVDA's ticker exchange and full company name?" --limit question.time=2m
```

Models are `provider/id`; DeepSeek offers `deepseek/deepseek-v4-pro` (default) or `deepseek/deepseek-flash` (fast). `tradingagents --help` lists `-p`, `--json`, `--model`, `--reasoning`, `--limit`.

4. Run each ticker in parallel. A plain `( … ) &` inside a foreground exec dies when the call returns, so write a script and start it with the exec tool's `background: true`:

```zsh
#!/bin/zsh
set -a
. /Users/horizon/.config/tradingagents.env
set +a
export TRADINGAGENTS_NO_UPDATE_CHECK=1 TRADINGAGENTS_SYNC=off
cd /tmp/ta_runs
for t in BILI TSLA GOOGL NVDA LULU; do
  (
    tradingagents --model deepseek/deepseek-v4-pro --reasoning high \
      -p "对 $t 做一次完整分析：给出评级、核心投资论点、关键风险和目标价，并在回答末尾列出主要数据来源。" \
      --limit question.time=20m > /tmp/ta_runs/$t.out 2> /tmp/ta_runs/$t.err
    echo "$t $?" > /tmp/ta_runs/$t.exit
  ) &
done
wait
```

`-p` prints the answer to stdout only when finished, so `.out` stays 0 bytes while running; `.err` contains harmless skill-frontmatter warnings and the Tauric-key notice. Five tickers finished in about two minutes. Read `/tmp/ta_runs/<TICKER>.out` for the report.

5. Explain the data boundary up front. Without `TAURIC_API_KEY` the CLI has only Yahoo quote/history, computed returns/risk/beta/indicators, and Polymarket prediction markets — no income statements, SEC filings, news, company profile, estimates or comps. Every rating and target is then technical-only. Ask for a complete analysis without naming a skill; `full-analysis` is not a skill in v1.0.3, and naming it makes the report open with a disclaimer instead of analysis. The agent will state what it could not fetch. If Horizon wants the fundamentals version, he needs a Tauric API key (https://tauric.ai/signup, stored with `tradingagents key tauric`); rerun then.

6. Report in Chinese with WhatsApp-safe bullets (no markdown tables), one block per ticker: close price, market cap, 52-week range and YTD move, rating and target/technical levels, two or three thesis bullets, key risks. Open with one shared note: date, model, and why the ratings are technical-only. Close with the offer to rerun with a Tauric key, and name the saved output files.
