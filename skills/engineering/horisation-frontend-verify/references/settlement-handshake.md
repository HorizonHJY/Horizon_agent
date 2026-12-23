# Settlement handshake: mark paid → confirm → close

Use when a ledger's transfer list must become a receipt: one side says the money left, the other says it arrived, and the book gets locked.

## Model

1. Keep the transfer list derived. Recompute it from participants and expenses on every read, with the same algorithm the client shows; never store the list itself.
2. Store one row per `(ledger_id, from_name, to_name)` with a unique constraint, an amount snapshot, `status` (`pending` | `confirmed`) and `confirmed_at`.
3. On read, delete a stored row whose amount no longer matches the recomputed transfer. An old confirmation must not bless a new number after an expense changes.
4. Add `closed_at` / `closed_by` to the ledger. Every write path — expense create/update/delete, participant add/remove, settlement mark/confirm — returns 409 once closed. The UI hides those controls and shows the close date.

## Authorization

5. Authorize before persisting. A mark endpoint must not create the pending row and check permission after: a rejected caller would leave a row the receiver can then confirm, and a real payer would be blamed for money they never sent.
6. Resolve the name to an account first (`lower(username)` or `lower(display_name)`). A resolved account acts only for itself: payer marks, receiver confirms. A free-text name with no account falls to the ledger creator, or nobody could ever move it. The creator has no blanket power over linked accounts.
7. Read the ledger as a dict in these checks (`bill['created_by']`), not as an ORM object; the serialiser returns a dict and attribute access raises a 500 exactly on the denied path.

## Close

8. Close in one transaction: re-read the ledger, recompute transfers, require every pair to have a `confirmed` row with the same amount, then write `closed_at` and commit. Checking in one session and writing in another lets an expense land between them, and the ledger closes with an unconfirmed, changed transfer.
9. Allow closing when the transfer list is empty (everyone already even). Gate only on "no pair is unconfirmed", never on `len(txns) == 0`; render the close control for a zero-transfer ledger too.

## Prove it before push

Run these against the local API with two cookie jars (`horizon`/`horizon`, `ann`/`Demopass123`) and read status plus the ledger's settlement rows after each call:

10. Receiver (or any non-payer) calls mark → 403, and the settlement rows are unchanged (no pending row left behind).
11. Confirm before mark → 409, still no row.
12. Payer marks, receiver confirms → 200 both; creator closes → 200; then POST an expense → 409.
13. Zero-transfer ledger (one participant, one expense split only to that participant) → close → 200.
14. Creator marks or confirms for a real account → 403; creator marks or confirms for a free-text name (妈妈) → 200.

## UI

15. Status chips: 未结清 / 待对方确认 / 已结清. Show 我已付款 only to the payer and 确认收到 only to the receiver; show 关闭账簿 only to the creator and only when every row is confirmed.
16. Mirror the account rule in the component: a name that matches a ledger member is that member's to act on; a free-text name falls to the creator. Otherwise the button appears and the server answers 403.
17. When closed, hide add/edit/delete and the participant picker, and state 账簿已于 <date> 关闭 above the rows.

## Balances that explain themselves

When the user asks what a derived balance means, answer in the UI: put the formula beside the cards and make each card open its own arithmetic. A number that cannot be checked reads as arbitrary.

18. State the formula in one muted line above the cards: `余额 = 已付 − 应分摊；正数应收，负数应付。`
19. Render each balance as a `<button class="card bal-card">` with an `aria-label` naming the person, then open a shared `Modal` with 已付 total, 应分摊 total (leading −), 应收/应付 in green/red, and one row per expense the person touched, signed per line (`付 +$X` where they paid, `摊 −$X` for their share).
20. Compute the drill-down from the same rows as the card total (`paid − share` per person) and assert in Playwright that the row amounts sum to the card net (京都 bill, bob: eight rows, −$565.92). Screenshot the modal at 390 and 834; the three summary tiles drop to two columns under 480px.
