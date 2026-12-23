---
name: web-pdf-export
description: Use when a page or list must export as a fixed-template A4 PDF: print CSS, browser save-as-PDF, then Playwright page.pdf verification.
---

# Export a page as a fixed-template PDF

Use when the owner asks for a downloadable PDF of a page, a list or a filtered set ("把商品做成 PDF，固定模板"). Build the print sheet from a print stylesheet. When the file must be shared from a phone, also add a dynamically imported client-side PDF path; see Mobile sharing.

## Procedure

1. Reuse the page's existing export entry. Add a `PNG | PDF` switch only when the owner explicitly wants both a share card and a document; if the goal is a share card, keep PNG alone and follow `share-card-export`. A second picker duplicates the filters and drifts.
2. Build the sheet as DOM, one container per page:

```css
@page { size: A4; margin: 0 }
.pdf-sheet { width: 210mm; min-height: 297mm; padding: 18mm; box-sizing: border-box; break-after: page }
```

Choose density from the record, not a fixed grid. Sparse cards (photo, title, price, tags) can sit 6-up (2 columns × 3 rows); a record with a description and several attributes needs a full-width row or one item per page. A multi-up grid with rich or few records leaves most of the sheet blank. Check the export with one item and with a full set, and make the last page's remainder look intentional.

### Variable-length content: flow, do not page

When sections differ in length (itinerary days, notes, mixed lists), one section per A4 page leaves most of a sheet blank. Use one continuous sheet and let the browser paginate:

```css
@page { size: A4; margin: 16mm 18mm }
.sheet { width: auto; min-height: 0; padding: 0; margin: 0 }
.section { break-inside: auto }
.row, .group { break-inside: avoid }
.heading { break-after: avoid }
```

Keep page margins on `@page`, never on the section: section padding applies once, so later pages start flush against the paper edge. Hide the app shell (`display: none` on the sidebar and topbar, zero the content wrapper's margins and padding) rather than absolutely repositioning a visibility-hidden page; normal document order is what lets every page inherit the `@page` margins. Keep a cover as its own section with `height: calc(297mm - <top + bottom margins>)` and `break-after: page`.
3. Style for paper, not screen: `print-color-adjust: exact` so the accent survives; hairline rules at 8% ink; no card shadows, no filled blocks, one accent colour; serif display for headings and the product's body font for text. Give every card the same photo box and price baseline so columns line up. Charts print only when their SVG strokes and legend dots also carry `print-color-adjust: exact`; size a donut near 96px so two plus their one-line legends fit across the A4 text width.
4. Hide the application shell under print with `display: none` on the sidebar and topbar and zero the content wrapper's margin and padding. Keep the `visibility: hidden` trick only for a single fixed sheet; on a flowing multi-page sheet the hidden app still occupies the flow and absolutely positioning the sheet drops the `@page` margins on later pages.

5. Wait for images before printing, or the last photos come out blank:

```js
await Promise.all([...document.querySelectorAll('.pdf-sheet img')].map(i => i.decode().catch(() => {})))
window.print()
```

Cross-origin photos need the same CORS-friendly URL variant the PNG export uses (a cache-busting query), or the print pipeline draws an empty box.
6. Tell the user the print dialog is where they choose "Save as PDF"; on iOS it is Share → Print. Do not claim a file was downloaded when the dialog opened.
7. Verify the real artifact, not the preview:

```js
await page.pdf({ path: '/tmp/export.pdf', format: 'A4', printBackground: true })
```

```python
import pypdfium2 as pdfium
d = pdfium.PdfDocument('/tmp/export.pdf')
for i in range(len(d)):
    d[i].render(scale=2.0).to_pil().save(f'/tmp/page-{i+1}.png')
```

`pdftoppm` is often absent; pypdfium2 is the portable rasteriser. Inspect every page with `view_image`.

Measure the printed margins too; a passing page count still hides content that starts at the paper edge:

```python
import pymupdf
d = pymupdf.open('/tmp/export.pdf')
for i, page in enumerate(d):
    pix = page.get_pixmap(dpi=72)
    w, h, n, s = pix.width, pix.height, pix.n, pix.samples
    top = next((y for y in range(h)
                if any(s[y*w*n+k] < 240
                       for k in range(0, len(s[y*w*n:(y+1)*w*n]), n))), None)
    print(i + 1, 'first ink', top, 'px', round((top or 0) / 72 * 25.4), 'mm')
```

Require every content page's first ink to sit at the top margin (16mm prints as about 45px at 72dpi); a centered cover is the only exception. Run one seeded multi-section document through the export before reporting, and state the page count it produced.
8. Check the numbers: N records produce the page count implied by the chosen density (`ceil(N / per-page)`); the last page carries the remainder without stretching the grid; footer page numbers read `Page n of N`; no title is clipped mid-line; photos and text share a baseline across a row.

## Share the PDF from a phone

Print is not a shareable file on iOS or Android; the print dialog only saves. Add a client-side PDF only when the owner explicitly wants a document; for sending listings to a chat, a PNG share card is lighter and avoids mobile canvas timeouts (see `share-card-export`). When the owner asks for a share button on the phone:

- If a real phone times out during multi-page generation, stop tuning timeouts: remove the client-side PDF path and keep print/desktop-only, or generate the PDF on the server. A phone cannot reliably rasterise several A4 pages.
- Keep the PDF as a separate document feature with its own entry, template and tests; do not co-locate it with the PNG share card or reuse the same modal. The content rules (all vs active, seller/date/contact) and pagination differ, and one failing mode drags the other down.

1. Generate a real `File` in the browser. Dynamic-import `html2canvas` and `jspdf` inside the generate handler only; render each `.pdf-sheet` at scale 2 on desktop and 1.5 at viewports ≤640px, add each page as JPEG quality 0.92 at 210×297mm, then `doc.output('blob')` and wrap it in `new File([blob], 'listings-YYYY-MM-DD.pdf', { type: 'application/pdf' })`.
2. Split generation from sharing. The share call must run directly in the share button's click handler: `navigator.share({ files: [file] })`. iOS rejects a share started after a long await or outside a user gesture.
3. Show a result block and a green primary "Share / Save PDF" button after generation. A footer label that changes from Generate to Download is not discoverable; users miss the second step.
4. Probe share support with a dummy File and render an explicit Download button, not only a share label. When `navigator.canShare({ files: [dummyFile] })` is true, show green Share plus an outline Download; when false, show a green Download only. Route Download through an object-URL anchor and never call `navigator.share` from it; revoke the URL after about 10 seconds. Desktop users expect a download control and do not discover that a Share button silently downloads.
5. Time-box every await and make close cancel instead of disabling it. A stalled font or image request otherwise leaves the loading overlay forever, and a disabled close under an overlay gives the user no way out. Wrap the waits: `fonts.load`/`fonts.ready` and each `img.decode()` 2.5s best-effort, html2canvas 30s per sheet and 90s total, `imageTimeout: 5000`. On timeout show a clear error and always release the overlay; closing sets a cancelled flag so later awaits return silently without a toast.
6. Keep Print / Save as PDF as the secondary vector option; do not replace it.
7. Verify the artifact: assert the Blob type is `application/pdf`, open it, and check page count and A4 size. In Playwright or Chrome, stub `navigator.canShare` true and false and assert Share+Download versus Download-only; stub `document.fonts.load` never to resolve and assert the overlay clears within a few seconds; assert the Download branch produces real PDF/PNG bytes. Check the result block at 390 and 1440. The real iOS share sheet cannot open headlessly; say one tap on a phone is still required.

## Rules

- If the owner rejects the PDF as unreliable or wrong, remove its code, UI, and dependency; do not keep both formats and patch around the failing one.
- Keep the print path vector: it is sharper and ships nothing new. A `jsPDF` + canvas path is only the second, dynamically imported option for phones that cannot share the print dialog; keep it out of the main bundle.
- Use `mm` for the sheet and padding, `pt` for type; mixing `px` into a print layout shifts margins between browsers.
- Clamp the title to two lines (`-webkit-line-clamp: 2`) so one long listing cannot push its price below the row.
- Print one page of real rows before reporting; seeded placeholder images make an export look broken even when the template is correct.
- A PDF record catalogue may include description, condition, category, pickup/delivery and fee, seller, contact, listed date, and status. A share card must not: export active items only and omit seller, views, and listing dates; add the owner's profile link instead.
- Keep an image preview's natural aspect ratio: never set fixed `width`/`height` attributes on the preview `<img>`. The canvas height changes with the number of records, so a fixed box stretches a single-item export; use `maxWidth: 100%; height: auto`.
- Place photos directly on the sheet background: do not wrap each image in a white card or border unless the page itself is white. A white frame around every photo reads as a defect on a warm background; set the photo container to `background: transparent; border: 0` and let the image carry the content.
