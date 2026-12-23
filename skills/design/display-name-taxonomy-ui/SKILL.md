---
name: display-name-taxonomy-ui
description: Use when a social UI shows usernames or free-text categories, or archive wording is unclear: display names only, curated slugs, archive-not-delete copy.
---

# Display names, curated categories, archive semantics

## 1. Audit identity surfaces
Run `rg -n "username|@\\{|detail\\.owner|sender" frontend/src` and list every place a person is shown: owner label, member chips/list, join requests, message headers, cards, aria-labels, titles, alt text. Mark which fields are display names and which are usernames, and include every `x || x.username` fallback, every key-shaped field interpolated into copy (`reserved_for`, `seller`, `buyer`), and every aria/title/alt/placeholder string. Sweep the fallback and copy shapes separately:

```
rg -n "\|\| *[A-Za-z_.]*username" frontend/src
rg -n "reserved_for|\.buyer\}|\.seller\}" frontend/src
rg -n "@\{name\}" frontend/src/i18n
```

Check: the list covers display fallbacks, i18n strings and key-as-label sites as well as direct renders; internal action sites are marked separately.

## 2. Add display fields server-side
In the group/user serializer add `owner_display`, `sender_display`, `display_name` populated from `User.display_name` with a neutral fallback (`Member` / `成员`). Never fall back to username. Keep `owner`, `sender`, `username` for authorization and actions.
Return an empty string when the user has no display name and `null` when the user row is missing; the UI maps both to its neutral label. Rewrite any test that pins a username fallback so it asserts the empty value instead.
Changing the serializer is half the fix. Grep every consumer of the new field and remove `|| <field>.username` in the same change, or the API returns `''` and the UI silently reintroduces the account name. Sweep the paired list endpoints too, not only detail pages: pending-review rows, the review composer's counterpart, wanted cards, deal/counterpart objects. Keep usernames only in route paths, room keys and internal comparisons.
A moderation console may show usernames because role, reset and delete actions target them; treat it as an explicit exception and say so in the report instead of churning it.
Check: a user with a blank display name serializes as `''`, a deleted user as `null`, and no visible label falls back to the account name.

## 3. Render display names only
Add a helper `displayNameOr(name, neutral)` and use it for every identity surface. Remove `@username`, raw username, and username in aria/title/alt. Pass the neutral fallback in from the dictionary (`t('common.member')`); a hardcoded English `Member` makes a Chinese page switch language mid-sentence. Reply drafts/mentions may use the internal username, but the visible label stays the display name.
A stored username used as a key (`reserved_for`, `seller`, `buyer`) never appears in copy; render a neutral status label such as Reserved instead of interpolating it.
Check: search the live page text/HTML for the username and `@`; zero hits in group UI, reserved labels and pending-review rows.
When a picker or filter dedups by name, keep the unique key separate from the rendered label: compare and exclude with `display_name || username`, render `display_name || neutral`. Using the neutral label as the dedup key collapses every member without a display name into one entry.

## 4. Curate the taxonomy server-side
Define a fixed list of slugs with EN/ZH labels in the backend. Validate create/update against it and return 400 for unknown. Expose `GET .../categories` returning the same list. Replace free-text inputs with a select; display localized labels from the API.
Check: each slug round-trips; arbitrary text is rejected; frontend options equal the API list.

## 5. Normalize legacy values safely
Add an idempotent startup migration that lowercases/trims existing values, keeps valid slugs, and maps everything else to the fallback slug (for example `other`). Do not delete rows. Log the count and prior distribution.
Check: run twice; the second run changes zero rows; the group count is unchanged.

## 6. State archive semantics accurately
Archive sets `archived_at`; it hides the record while keeping members and messages. The confirmation must say hidden, kept, not deleted. Do not promise restore unless an unarchive endpoint exists. Do not use destructive styling for archive.
Check: dialog text contains hidden/kept/not delete; cancel leaves the record active.

## 7. Verify live
Run backend tests for validation and migration, then `npm test` and build. In a browser at 390 and 1440 in both languages, open a real record, confirm owner/member/request/message labels contain no username, count the category options, and read the archive dialog. Check console errors.
Check: screenshots are from the deployed app, not a static harness; no username appears in the body.

## 8. Carry display identity into navigation targets

When a list row opens a chat or profile, pass the real `display_name` and `avatar_url` returned by the API; never build a synthetic target with `display_name = username` or a null avatar. Keep the username only as the room/authorization key. This prevents a correct room from rendering an account-id-looking header.
Check: open a chat from meetup history; the header shows the real display name and avatar, and the request still uses the existing username room.

## User preferences
- Never expose account usernames in the UI; use display name with a neutral fallback.
- Categories are curated; users select, never type.
- Archive is hide, not delete.
