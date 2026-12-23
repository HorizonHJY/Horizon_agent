---
name: share-link-membership
description: Use when a share link or typed name should put a record on another account's list (bill, trip, room): membership row, list union, link on hit, prove as recipient.
---

# A share link that also joins the record

A record opened by id is viewable but not owned: the recipient's list filters by the creator, so the shared record never appears in their account. Persist a membership row when the link is opened.

1. Check the route gate against the recipient's role before writing join code. If the page sits behind a feature or plan gate their role does not satisfy, the guard sends them home before the join runs and the link is dead for them. Ask the owner whether to open the feature or to allow anyone holding a valid join code. If the page is behind auth, also apply `deep-link-through-auth`: the join code must ride in the login URL (`?next=`) or it is lost when an in-app browser hands the link to an external browser.

2. Add a membership table next to the record; the creator stays on the record's own `created_by`:

```python
class BillMember(Base):
    __tablename__ = 'bill_members'
    id       = Column(Integer, primary_key=True, autoincrement=True)
    bill_id  = Column(String(10), nullable=False, index=True)
    username = Column(String(64), nullable=False, index=True)
    added_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (UniqueConstraint('bill_id', 'username', name='uq_bill_member'),)
```

3. Join on open, not through a separate button: the page's `?join=<code>` effect posts to an idempotent endpoint, then selects the record and shows a one-line confirmation. Use POST; a GET that mutates is replayed by prefetch, crawlers and link scanners.

4. Union owned and joined rows in the list query, dedupe by id:

```python
rows = s.query(Bill).filter_by(created_by=username).all()
joined = {bid for (bid,) in s.query(BillMember).filter_by(username=username).all()}
if joined:
    rows += s.query(Bill).filter(Bill.id.in_(joined)).all()
```

5. Return the access list with the record: `members: [{username, display_name, avatar_url, is_owner}]`, creator first, deduped by username — the creator can also sit in the membership table, and duplicate React keys break the list. Render it as a labelled row under the record title (for example "可访问") that every member sees, with the owner marked. Keep that summary row in the header even after add/remove moves into its own tab: the header answers "who can see this?" without a click, and a tab label alone leaves the owner asking whether the list disappeared.

   Render each member as an avatar chip: avatar plus name, tapping it opens `/u/<username>`, and a non-owner, non-self chip carries a small button that posts `POST /api/friends/requests {to_user}` when that account is absent from `GET /api/friends/list`. Toast the result and stay on the record.

6. Verify with two accounts, not one:
- owner creates the record and copies the join link;
- second account opens the link signed out, signs in, and lands on the record with the join confirmation;
- the second account's list now contains the record;
- the record's access list names both accounts;
- opening the same link again adds no duplicate row.

```bash
curl -s -c /tmp/u.txt -X POST $BASE/api/auth/login -H 'Content-Type: application/json' -d '{"username":"<user>","password":"<pass>"}'
curl -s -b /tmp/u.txt -X POST $BASE/api/<entity>/<id>/join
curl -s -b /tmp/u.txt $BASE/api/<entity>/my
```

7. Do not copy the record on join. A copy diverges on the next edit and doubles storage; membership points at the one row both sides edit.

## Rules

- Membership is per account, not per typed participant name. A bill can list 妈妈 as a participant with no such account. Default to keeping the two lists separate and label the account list as access, not participants. When the owner asks for one entry point, resolve the typed name against accounts first (`username` or `display_name`, case-insensitive): a hit writes the membership rows and the free-text participant row together, a miss stores the name only. Return the outcome as a `linked` field and render it, so the owner can tell "added to their own list" from "saved as a name only".
- Default a missing avatar to one local fallback (`/avatars/fox.svg`); a broken image in an access list reads as a missing member.
- Keep the join endpoint idempotent: the same link is opened more than once, and a double insert must not error or duplicate.
- Show the access list to every member, not only the creator; the usual question is "who can see this?".
- Backfill legacy records at startup instead of treating it as optional: old ledgers look empty and the owner reports missing members. Link each free-text participant name to an account, mirror the membership onto the related record (a plan's bill), and keep it idempotent with `INSERT OR IGNORE`. Run the mirror after the source backfill in the same startup path: when the plan module initialises before the bill module, the mirror copies an empty set and the plan stays memberless.
- Match on accounts case-insensitively: `lower(username) = lower(name) OR lower(display_name) = lower(name)`. `Joe` and `Vivian` do not equal `joe` and `vivian` under a plain `=`.
- Add an owner-only "add member by username" control for typed names that match no account (a participant `haotian` whose account is `hkuo`); validate the account exists and list the unmatched names for the owner instead of guessing.
- Write the membership row into every table the account needs at once, not only the one the current screen reads. A trip owns a bill, so the add-member handler inserts into both `travel_plan_members` and the bill's member table in the same request; one-sided inserts show the trip on the owner's screen and nothing on the recipient's.
- Prove the add as the recipient: sign in as the added account and call its list endpoint. An owner-side refresh only re-reads rows the owner already sees.
- Assert the login response before reading anything from it. A failed sign-in returns an error body with a non-success status, and every later call from that cookie jar returns an empty list or a null body that looks exactly like a missing feature. Print the login body and stop when it lacks the success message.
- When a new block answers the same question as an existing tab (who can see the record vs who you split money with), put it inside that tab. A fourth tab splits one question across two screens and the owner asks for the merge again.
