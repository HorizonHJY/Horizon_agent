---
name: blind-two-sided-reviews
description: Use when two parties review each other after a deal and rewards or XP are attached: schema, blind reveal, API redaction, exactly-once payout.
---

# Two-sided blind reviews with rewards

Use when a completed deal should collect a review from both sides, hide each review until both submit (or a timed window closes), and pay a reward such as XP.

## Schema

- One review row per party per deal: `UNIQUE(deal_id, from_user)`. Do not rely on the model definition alone on an existing SQLite table; verify the index with `PRAGMA index_list('reviews')` and add an app-level existence check before insert.
- Store `to_user` derived on the server from the deal, never from the request body.
- Reward events get their own uniqueness: `UNIQUE(username, kind, ref)` with `ref = deal_id`, so retries cannot pay twice.

## Reveal rule

- A review is visible when both sides have submitted, or when `created_at + window` has passed. Default the window to 7 days and expose it as one constant.
- One visibility function decides for both the API and the UI: own review always visible; counterpart's only when the rule passes.
- Redact rating, tags and note from the API while hidden. Do not send the fields and hide them client-side.

## Reward settlement

- Pay the reviewee's rating-based reward only when the review becomes visible. Paying it at submit time leaks the rating through the recipient's reward total during the blind window, which defeats the blind and invites retaliation.
- Pay the reviewer's own fixed reward at submit time. It does not encode the other side's rating, so it cannot leak; withholding it silently removes the incentive to review. Use a separate event kind (`review`) from the reviewee kind (`review_recv`) so their uniqueness keys never collide.
- Settle by looping over the deal's visible reviews after a submit, and again lazily when the profile is read, so the timed path eventually pays without a scheduler.
- Make the award idempotent and transactional: insert the reward event and increment the total in one transaction; a unique-violation means already paid, return without incrementing.

## States and edges

- A closed or restored deal must not surface one-sided reviews on the profile or in the rating aggregate; filter by deal status in both the list and the summary query.
- Reject a review on a closed deal. Keep the deal's own status transitions out of the review endpoint.
- A third party must get 403 on submit and must not see hidden reviews or trigger a payout.

## Verify

- Submit one side: no reward change, counterpart review still redacted.
- Submit the second side: both sides' rewards settle once.
- Retry the same submit: no second reward, response is duplicate/409.
- Read the profile after the window: aged-out review is visible and settled.
- Restore the deal, then read the profile: the one-sided review disappears.
- Run the checks against a copy of the DB, never the live file.