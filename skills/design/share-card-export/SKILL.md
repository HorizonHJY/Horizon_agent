---
name: share-card-export
description: Use when a list must export as a shareable image card: PNG render, mobile Web Share, desktop download, active-only content, time-boxed rendering.
---

# Shareable image export

Use when the owner wants to send a set of listings or records as one image for chat, not a printable document.

## Choose one format

- Default to a single PNG share card. Do not add a PDF toggle; a second mode doubles the failure surface and mobile PDF generation is CPU-heavy.
- Use a PDF only when the owner explicitly asks for a printable document or record catalogue. If the owner rejects the PDF, delete its code, UI, and dependency; do not hide the entry.
- Render a card about 420px wide at 2×. Do not build A4 pages for a share card.

## Content

- Export only the status the owner names, usually active. Exclude sold, paused, and reserved.
- A share card is not a catalogue: omit seller name, view count, and listing dates. Keep title, price and original price, condition, category, delivery, description.
- Add the owner's public profile link (`<host>/u/<username>`) when asked; URL-encode the username.
- Delivery copy: 可自提 / 可免费配送 / 配送费 $5; English Pickup / Free delivery / Delivery $5. Join parts with " · ".
- Show the first photo with `object-fit: cover` and a `+N` badge when more photos exist. Do not stretch the image or render every photo.
- Never translate user content.

## Render and share

- Try client-side html2canvas only when the card is small and a real phone completes it.
- If a real phone times out or the card carries many photos, move rendering to the server instead of tuning timeouts: Pillow draws an 840px card from the listing rows, a login-protected endpoint returns `image/png` for the caller's active listings, and the PNG is cached for 60 seconds by user, language and listing revision. Require login, filter to the caller's active listings, fetch photos server-side with a short timeout and a placeholder, and redact contact. Delete the client-side preview card and renderer after the move; show a count or the generated image so the server layout is the only layout.
- Bundle an OFL CJK font subset for Pillow and record its coverage; Pillow cannot load woff2.
- After the move, the frontend fetches the blob and only previews, downloads and shares it; delete html2canvas and every client-side image decode or font wait. Assert html2canvas and its chunk are gone from package/lock and the build.
- Time-box the fetch (30s) with AbortController; closing cancels the fetch and releases the overlay. Do not disable close under the overlay.
- After rendering, show a result block with a green primary "Save / Share image". Call `navigator.share({ files: [file] })` directly in that button's click handler; iOS rejects a share started after a long await.
- Desktop: show an outline Download plus Share when `navigator.canShare({ files: [file] })` is true; show a green Download only when it is false. Download uses an object-URL anchor and never calls share.
- Mobile: show only Save/Share. Hide Download; anchor downloads are unreliable on iOS and can navigate to the page.
- Remove Regenerate. The user wants Download or Save/Share, not a third state.
- Put the success toast in the page content below the tab bar, not fixed over the avatar. Show export errors inside the dialog.

## Category promo pack

- When the owner wants to promote the whole shelf rather than one seller's list, render one board per non-empty category and return a ZIP instead of a single card: `<slug>.png` entries, `market-<YYYY-MM-DD>.zip`, 1080px boards with a 3-column grid, category header and a site+date footer.
- Keep the board free of seller names, view counts and listing dates; it goes to strangers. Category order follows the app's category table, unknown slugs last.
- Gate the endpoint to the owner role, not to "has own listings". A whole-market export must render even when the owner has zero listings; a button placed inside the seller's own-listings toolbar disappears exactly for the person who needs it.
- Cache each board for 60s keyed by the listing ids and language; do not cache a board built while an image fetch timed out, or a second click keeps the placeholders.
- Fetch photos with a bounded pool and a per-request deadline; a failed image gets a placeholder and never fails the board. Paginate within a category instead of clipping.
- Decode JPEGs at draft scale before resizing: call `Image.draft('RGB', (tile*2, tile*2))` on the opened file before `exif_transpose` / `ImageOps.fit`. A 12–24 MP phone photo decodes in about 0.1 s at draft scale versus about 0.5 s at full size with the same 312 px result, so a 30+ photo category pack finishes cold in about 40 s instead of running into the deadline.
- Give the all-category pass a 30 s deadline, not 8 s. With a short deadline the pool stops in category order and the later categories come out as whole boards of placeholders.
- Verify: ZIP entry count equals the number of non-empty categories, non-admin gets 403, a category with more than one row of tiles does not clip, and the download rejects a JSON error body before saving.
- When a board is reported to have no images for some categories, measure before changing code: count image rows per category in the source DB, fetch each cover URL and record the status, then run the renderer's own fetch path with the service's interpreter (read the ExecStart path from the systemd unit; the login shell's python may lack the app's packages) and print missing, pending and elapsed per category and for the full pool. A whole category blank while missing is 0 points to a cold first fetch or a cached placeholder, not missing rows; a slow full pool against a single short deadline is the suspect only when pending is non-zero.

## Verify

- Run unit tests and build; assert no PDF or jspdf remnants.
- In a browser, generate at 390 and 1440 in both languages. Assert active-only, no seller/views/dates, profile link, `+N` badge, delivery wording, and the correct button set.
- Inspect the rendered PNG bytes, not only the preview, and confirm the console is clean.
- Stub a stalled font and a stalled canvas; assert the overlay clears and an error appears.
- The real iOS/Android share sheet cannot be exercised headlessly. State that one tap on a phone is required and ask the owner to confirm.

## Rules

- Reuse the existing export modal; do not add a second picker.
- Check the card with one item and with the full set; the layout must not stretch or clip.
- Do not add jsPDF for a share card.
