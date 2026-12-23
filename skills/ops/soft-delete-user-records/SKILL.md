---
name: soft-delete-user-records
description: Use when a user deletes their own chat, history, or records: deleted_at migration, filtered reads, owner-scoped delete, retention note, prove rows kept.
---

# Delete a user's records without losing the data

Use when the owner asks for a way to remove their own conversation, history, or list entries, and the product keeps an archive for analysis.

1. Name the unit being deleted: one parent record (a chart, a trip, a listing) or all children of it (follow-up turns, messages). Scope the delete to owner column + parent id; never delete by parent id alone.
2. Add a nullable `deleted_at` column instead of removing rows, and migrate additively at startup:

```python
cols = {r[1] for r in conn.execute(text('PRAGMA table_info(table_name)'))}
if 'deleted_at' not in cols:
    conn.execute(text('ALTER TABLE table_name ADD COLUMN deleted_at DATETIME'))
```

3. Filter every read that feeds a user surface: list, detail, counts and search. Grep the model name and fix each query; one unfiltered list resurrects deleted rows.
4. Write the delete as a scoped update returning the count:

```python
def clear_items(parent_id, username):
    return s.query(Item).filter(
        Item.parent_id == parent_id,
        Item.username == username,
        Item.deleted_at.is_(None),
    ).update({'deleted_at': utcnow()}, synchronize_session=False)
```

5. Authorize before mutating: load the parent with its owner check (`get(parent_id, username)`) and return 404 when it is not theirs; a wrong owner must leave every row untouched. Return `{ok: true, deleted: n}`.
6. Put the control next to the list it clears, hide it when the list is empty, and confirm once. The confirm text states the record disappears from the user's view while the site keeps an archive for analysis; do not promise a hard delete.
7. Clear local state from the response and re-read the list, so the button disappears in the same render.
8. Verify against a real row, not a hand-made fixture: clone a real parent and two child rows, call the route as the owner, then as another account.

```sql
select count(*), sum(deleted_at is not null) from items where parent_id = ?;
```

Require: owner call returns `deleted = 2`; the list API returns 0; the rows still exist with `deleted_at` set; the other account gets 404 and its own rows stay untouched.

## Rules

- Never hard-delete a user's AI output, messages, or ledger rows; the archive is the point and the retention sentence must match what the code does.
- Do not use a status enum as the tombstone when other statuses drive jobs; a separate `deleted_at` keeps polling and retries working on rows the user can no longer see.
- Filter exports and share links through the same read path; a PDF or public page that reads the raw table leaks deleted content.
