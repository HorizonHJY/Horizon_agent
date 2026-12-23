---
name: daily-stable-feature
description: Use when a page needs a card that stays the same for one user all day without a model call per visit: hash pick, cache row, fallback.
---

# Daily stable feature ("today's card")

Use when a product needs one item per user per day — a daily tarot card, quote, challenge, prompt — that must not change on reload and must not call the model per render.

## Shape

1. Pick deterministically, never randomly.

```python
h = hashlib.sha256(f'{prefix}:{username}:{day}'.encode()).digest()
idx = int.from_bytes(h[:8], 'big') % len(deck)
variant = h[8] % 2          # upright/reversed, or any binary attribute
```

Take `day` from the product's business-timezone date helper, not the server clock: a UTC host rolls over at the wrong hour for the users. Prefix the hash input with the feature name so two daily features cannot collide for the same user and day.

2. Cache one row per user per day: `UNIQUE(username, day)` plus the chosen item, its variant, the generated text, and a `source` column (`ai` / `fallback`). Read the row first and return it unchanged — that is what makes a reload cheap and stable.

3. On a miss, generate, then write. Two concurrent requests race the insert; catch the unique-violation and re-read the row instead of failing, so the loser returns the winner's content.

4. A model failure must not remove the card. Build a sentence from the item's own keywords, store it with `source='fallback'`, and still return a card. An empty slot teaches the user the feature is broken.

5. Register a small daily quota (three per user per day is enough): normal use spends one, the rest covers retries after a timeout or a parse failure.

6. Front end: a skeleton with the final layout, not a spinner that collapses the page; render nothing at all when the request fails so the home page is never blocked; link through to the full experience from the card.

## Proof before shipping

Call the endpoint twice as the same user and compare:

```
#1 card.id=... variant=... cached=false source=ai
#2 card.id=... variant=... cached=true
```

Same id and variant on both, and `cached` true on the second, proves stability and that the model is not billed twice. Recompute the hash independently and confirm it matches the returned item; a modulo or byte-offset error otherwise ships silently.

Print the raw JSON before asserting on fields. These payloads nest the result (`{ok, cached, daily:{card, text}}`), so reading the top level reports `card=None` on a response that is correct.

## Rules

- Never `random()` for the pick and never seed a generator with the clock: the card changes mid-day or after a restart.
- Use one day string for both the hash input and the row key; two formats (date vs datetime) silently produce two cards.
- Do not regenerate the text on every view to "freshen" it — that is the cost this design exists to remove.
- Keep the fallback deterministic too: the same card must produce the same sentence all day, or the stability claim breaks on the AI-error path.
