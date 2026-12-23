# Add a field to existing rows, then backfill them

Use when a feature needs a new attribute on a table that already has rows
(a spending category, a colour key, a flag), and the live data must show a
sensible value without re-entering everything.

## 1. Add the column additively

In the db module's `init_*` function, check `PRAGMA table_info(<table>)` and
`ALTER TABLE ... ADD COLUMN` only when missing, then backfill the default in
the same pass:

```python
cols = [r[1] for r in c.execute(text('PRAGMA table_info(bill_expenses)')).fetchall()]
if 'category' not in cols:
    c.execute(text('ALTER TABLE bill_expenses ADD COLUMN category VARCHAR(32)'))
c.execute(text("UPDATE bill_expenses SET category = '其他' WHERE category IS NULL OR category = ''"))
```

Restart the local server and confirm the column exists before touching code:
`python -c "import sqlite3;print([r[1] for r in sqlite3.connect('_data/market.db').execute('pragma table_info(bill_expenses)')])"`.

## 2. One allowed list, server-side, with a default

Define the allowed list and the default constant in the db module next to
the model. Every serialiser returns `e.field or DEFAULT`, and every writer
takes the field with the default in its signature, so an old client cannot
write NULL or invent a value.

## 3. Wire every writer, not just the one in front of you

The same table is often written from two blueprints (standalone bill split
and travel plan). After editing one:

```bash
grep -rn "add_expense(\|update_expense(" Backend/ --include='*.py'
```

Each call site must pass the new argument. Read the value in the handler,
strip it, and coerce anything not in the list back to the default; return
200, not 400, so an old tab never blocks a save.

## 4. Share the list with the frontend

Put keys and colours in one module (`frontend/src/lib/expenseCategories.js`)
and import it from both the form's `<select>` and the summary chart. Two
hardcoded lists drift and the chart then shows a slice the form cannot pick.

## 5. Prove the render

- `npm run build`.
- Seed a few rows with different values through the API, then assert the
  chart's segment count equals the distinct values: `p.locator('.exp-pie__legend li').count()`.
- Check the legend numbers against the sum of the rows, and screenshot 390
  and 1440.

## 6. Backfill production after the deploy, not before

Old production code ignores or rejects the new field, so the deploy must be
green first. Then write each existing row through the site's own API:

1. Log in with `curl -c prod.txt -X POST https://<site>/api/auth/login -H 'Content-Type: application/json' -d '{"username":"...","password":"..."}'`.
2. `curl -s -b prod.txt https://<site>/api/<resource> -o rows.json`, then build one payload file per row in Python from the row's own fields plus the new value.
3. `curl -b prod.txt -X PUT <row url> -H 'Content-Type: application/json' --data-binary @payload.json`; print the status and the returned value.
4. Re-fetch the collection and recompute the aggregate; the totals must match the expected sum and each expected value must appear.

Python `urllib` gets 403 from this site's bot protection; `curl` with the
cookie jar is the working path. Do not conclude the endpoint is broken from
the 403.

## 7. Verify the loop covered every row

A `while IFS=$'\t' read` loop silently drops the last line when the input
file has no trailing newline. Either end the file with a newline or count:
prepare N payloads and require N status lines at the end. One row of twelve
was missed this way and only the aggregate check caught it; always finish
with the summary, not the loop output.

## 8. Summaries built on the new field

When the same rows get two summary views (a category donut and a payer
donut), keep one chart component with a `by` prop and give the second
grouping its own palette; a copied component drifts and the two legends can
disagree on the total. Assert both containers render and both legends sum
to the same total.

When the ledger sits in a section that must start folded, assert the body
selector count is 0 before the click and greater than 0 after, holding the
expected date groups. An open-state screenshot cannot prove the default.
