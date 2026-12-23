---
name: naive-utc-timestamp-display
description: Use when a relative time shows 'in N hours' or a date is off by a timezone: offset-less SQLite UTC timestamps parsed as local time.
---

# Naive UTC timestamps shown in the future

Use when a message or record reads "in 4 hours", "in 2 minutes", appears after older items, or a day label is off by the client's UTC offset, while the stored time is actually in the past.

1. Read the raw API value first. SQLite/SQLAlchemy `DateTime` with `default=datetime.now(timezone.utc)` serialises as an offset-less ISO string such as `2026-12-15T22:37:00`. There is no `Z` and no `+00:00`.
2. In JavaScript `new Date('2026-12-15T22:37:00')` is parsed as **local** time. In Chicago (UTC−6) a message from 2 hours ago is then 4 hours ahead of `Date.now()`. Print `Date.now() - new Date(raw)` on the live value to confirm it is negative by the UTC offset.
   Check: the gap equals the client's UTC offset minus the message age.
3. Check the relative-time branch as well: `if (ms < 86400 * 1000)` is true for negative `ms`, so a future timestamp still goes to the relative formatter with `-ms` and prints "in …". The guard needs `Math.abs(ms)`.
4. Fix the parse in one helper beside the formatter:
   ```js
   function parseTs(isoStr) {
     if (!isoStr) return NaN
     const s = String(isoStr)
     if (/[zZ]$|[+-]\d\d:?\d\d$/.test(s)) return new Date(s)
     if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return new Date(s + 'T12:00:00Z')
     return new Date(s.replace(' ', 'T') + 'Z')
   }
   ```
   Use it in `timeAgo` (`const ms = Date.now() - parseTs(isoStr)`), clamp future values with `fmt.relative(-Math.max(0, ms))`, and keep the date fallback for older items.
   Leave zoned strings untouched: some endpoints already send `-06:00` or `Z` (chat bubbles), and appending `Z` blindly moves them six hours backwards. Check what the endpoint actually returns before deciding.
   Treat `YYYY-MM-DD` date-only strings as noon UTC (or leave them date-only): `new Date('2026-12-17')` is UTC midnight and shows the previous day in Chicago.
   Check: a 2-hour-old naive UTC string renders "2 hours ago" and never "in …"; a `YYYY-MM-DD` renders the same calendar day.
5. Audit other raw `new Date(created_at)` uses in the same page or chat view: sorting is fine with a constant offset, but day separators (`isSameCtDay`, yesterday checks) can label an evening message as tomorrow. Fix those with the same helper and test one timestamp just before midnight UTC.
6. Add a unit test with a fixed `Date.now` stub: naive UTC two hours ago → past phrase; an offset-bearing string (`...Z`) → unchanged; one second in the future → "just now"/clamped; no "in". Include a date-only value, a DST date and a `Z`-bearing value. Run the formatter tests under both `TZ=UTC` and `TZ=America/Chicago` in child processes (`TZ=America/Chicago node --test ...`): setting `process.env.TZ` at the top of an ESM test file is hoisted and does not change parsing, so a test that relies on that line passes without testing anything. Check: the Chicago run renders `2025-04-07` as April 7, not April 6. Mutation-check the date-only tests: temporarily delete the noon-UTC branch and confirm they fail; a date-only test that still passes without the branch proves nothing. When a review reports a date-only P1, reproduce it against the exact reviewed commit (check the branch diff) before dispatching a fix; a reviewer can describe a version that was never on the branch.
7. A timestamp shape is shared by every consumer of that API field. Before editing one page, search the repo for every `new Date(<field>)` and date parse of the same shape and list them in the report. Prefer one fix at the source (serialise UTC with a trailing `Z` or an explicit offset from the API) so every consumer and future page is correct; a client-only parse patch is allowed only when the wire shape must stay for already-shipped clients, and then every consumer in the repo is fixed in the same change. When the app has a shared formatter (for example `fmt.js` `date` / `time` / `datetime` / `monthDay` / `weekdayDate`), export `parseTs` there and route every formatter function through it, then replace the remaining raw `new Date(...)` call sites; one shared parser fixes every formatted call site at once. Check: the search returns no remaining raw parse of that field, or the report names each one and says why it is left. Also search for early short-circuits that bypass the shared formatter, such as a `dateOnly` branch that returns before calling `fmt.date`; a consumer that short-circuits still shifts a date-only value by a day and must call `parseTs` or be deleted.

## Verify
- Run the frontend tests and build; reload the page or restart the PWA and confirm the message reads as past.
- Report the UTC offset math and the exact field/API value shape that caused it.
