---
name: memory-embedding-repair
description: Use when memory semantic search returns nothing, or reports Embeddings unavailable / Vector search paused, or warns the embedding provider is down. Diagnoses the provider error and restores the index without deleting memories.
---

# Repairing the memory embedding index

Memory recall needs an embedding provider to index files and serve semantic search. When it fails, search degrades silently: queries return nothing and a warning says the provider is unavailable. Fix it without touching stored memories — the index is derived and safe to rebuild.

## Diagnose first

Run `openclaw memory status --deep --agent main` and read the "Embeddings" and "Embeddings error" lines. They name the exact failure; do not guess the provider.

## The OpenAI 429 credits error

`credit_balance_exhausted` / `insufficient_quota` on OpenAI embeddings means the platform API account has no credits. Upgrading a ChatGPT Plus/Pro subscription does not fix it: the subscription and the platform (platform.openai.com) billing are separate. The fix is to add platform credits, or switch provider below.

## Which providers actually serve embeddings

- OpenAI (`text-embedding-3-small`) — needs platform credits, paid.
- DeepInfra (`BAAI/bge-m3`) — free tier, good for mixed CJK/English memory.
- Bedrock (Titan/Nova) — AWS billing.
- Ollama — local, free, but a separate local service to run.
- DeepSeek exposes chat completions only — no embeddings endpoint, so it cannot back memory search.

## Switch provider and rebuild

Set the memory search provider in `~/.openclaw/openclaw.json` under `memory.search.provider` (for DeepInfra: `"deepinfra"`), with that provider's API key present, then rebuild:

    openclaw memory status --index --agent main

Force a full reindex when the classifier changed or the index is stale:

    openclaw memory index --force

## Prove it

Re-run `openclaw memory status --deep --agent main` and confirm `Embeddings: ready`, `Vector search: paused` is gone, and `Indexed: N/N files` shows a non-zero chunk count. Then run `openclaw memory search "<a known phrase>"` and require a real hit. Rebuilding calls the embedding provider and may incur provider cost, so confirm the billing situation before a large reindex.
