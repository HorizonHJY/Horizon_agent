---
name: verify-external-api-before-shipping
description: Use when shipping a vendor API (AI model, payment, SMS, OCR). A build pass does not prove the endpoint or model name exists; one real call does.
---

# Verify an external API before saying it's done

A feature that calls a vendor API — AI model, payment gateway, SMS, embedding, vision, OCR, geocoding — has three things that unit tests cannot catch:

1. **The model/endpoint/version name may not exist.** Vendor catalogs change; names from memory expire. `deepseek-vl2` has been renamed, retired, or folded into another model since the training cutoff.
2. **The request shape may be wrong.** Content-block vs plain string, image_url vs image.data, system message vs system param — same vendor, different models.
3. **The response shape may be wrong.** A thinking model returns `reasoning_content` and chews max_tokens before writing content; a JSON-mode call may wrap or escape the body.

Build passing + unit tests passing proves none of this. They prove your string handling is OK. The round-trip is what proves the feature is OK.

## Steps

1. **Verify the model/endpoint name against the vendor**, not from memory:
   - OpenAI-compat: `GET /models` with the key
   - Anthropic: check `models.list()` or docs — never retype a name from memory
   - If no listing endpoint, `web_fetch` the vendor's current docs page
   - One key usually serves several model names: the flagship is not automatically the one with the capability you need, so treat the listing as candidates to probe
   - When the only probe is a vendor CLI (`claude --model <id> -p ...`, `codex exec -m ...`), a normal reply does not prove the id exists. The CLI can print a warning such as `[claude-code:unrecognized_model] {"model":"..."}` and answer with its default model, so stdout still looks successful. Treat any unrecognized-model or fallback warning as unsupported even when content returns, and confirm the resolved model from response metadata or the vendor's list. A subscription page that displays the model is not evidence the CLI exposes it; `openclaw models refresh` only mirrors the provider catalog, so a model missing after refresh cannot be enabled by adding it to the allowlist.

2. **Make one real round-trip with real payload** before committing:
   - Get the key: ssh to the host that already holds it, read it into `env`, NEVER paste it into chat
   - Hit the production endpoint with a representative input (one real listing photo, one real tarot spread, etc.)
   - Print `status`, `body[:400]`, `usage` — not just "ok"
   - Confirm parse succeeds on the real reply
   - Confirm the reply names something only present in the payload — the object in the photo, a figure from the document; a clean 200 that answers generically or says it cannot see the image means that route is text-only
   - If the call returns a 400 that names a field you are sure you sent, suspect the transport before the endpoint: a handler reading `request.get_json()` rejects form-encoded input, and a multipart handler ignores JSON. Print the exact request encoding you used and switch it, then retry once before filing the endpoint as broken.

3. **Think about reasoning tokens.** If the model's response has a `reasoning_content` field or `reasoning_tokens` in usage, your `max_tokens` budget must cover BOTH the thinking and the output: a 600 budget that comes back with empty content spent all of it reasoning, so budget 2500 when the same reply must also carry JSON.

4. **If you can't run a real round-trip, be honest.** Say "推了但没真测, 等上线你发一张图我盯日志" — do not say "推完了". A broken feature that claims success is worse than an acknowledged untested one.

## What to put in the commit message when it's verified

- The model name you confirmed exists
- The round-trip cost in cents and seconds
- The shape confirmed against real response

## When this applies

Any feature introducing a NEW call to an external service. Changing a prompt against an already-proven feature doesn't need the full round-trip (the shape is already verified).

## When this doesn't apply

- Pure internal logic (no vendor call)
- A model/endpoint already proven in another feature in the same session's work
