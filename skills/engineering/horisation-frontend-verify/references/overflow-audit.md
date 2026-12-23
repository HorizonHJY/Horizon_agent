# Tablet and phone overflow: find the box, then fix the cause

A report of text or inputs sticking out on a tablet is usually a box 8-12px wider than its card, not a page that scrolls sideways. `document.documentElement.scrollWidth === innerWidth` can be true while a card's child is still painted past its border.

## Measure at the widths the user holds

Run this in the logged-in page (Playwright script inside `frontend/`), at 744, 768, 820 and 834 portrait, plus 390 and 1440:

```js
const res = await page.evaluate(() => {
  const vw = innerWidth, bad = []
  document.querySelectorAll('body *').forEach(el => {
    const cs = getComputedStyle(el)
    if (cs.display === 'none' || cs.visibility === 'hidden') return
    const r = el.getBoundingClientRect()
    if (r.width < 2) return
    const over = Math.round(r.right - vw)
    const so = el.scrollWidth - el.clientWidth
    if (over > 1 || so > 1) bad.push({ tag: el.tagName, cls: el.className, over, so,
      w: Math.round(r.width), sw: el.scrollWidth, cw: el.clientWidth })
  })
  bad.sort((a, b) => (b.over + b.so) - (a.over + a.so))
  return { vw, docW: document.documentElement.scrollWidth, bad: bad.slice(0, 8) }
})
```

Read the result like this:

- `over > 0` on a card child: the child is wider than the viewport. Fix the child.
- `docW === vw` with `so > 0` on a card child: the card clips or paints over its edge. That is the sticks-out report.
- `so > 0` on a container with `overflow-x: auto` (category chip strips, deck fans): expected; exclude it instead of fixing it.
- 1-3px `so` on a Font Awesome `<i>`: glyph box rounding, not a layout defect.

## Causes and fixes seen here

Bootstrap rows carry negative side margins (`margin-left/right: calc(-.5 * gutter)`) to align columns with an outer container. Inside the app's padded cards that makes the row box up to 8px wider than the card at tablet widths. Zero them once for page content:

```css
.main-content .row { margin-left: 0; margin-right: 0; }
```

Column padding still supplies the visual gutter; re-screenshot a page you did not change to confirm nothing looks flush or cramped.

A flex or grid child holding an input or a long label will not shrink without `min-width: 0`. Add it to the wrapper (the `display:flex` box, the grid item) and to the number-input container.

Set breakpoints from the content width, not the viewport: with the 240px sidebar open, an 834px tablet leaves about 560px of content. A converter that waits until `max-width: 640px` to stack is still three columns at 834 and overflows before the phone breakpoint. Stack it at `max-width: 900px`.

## Paired panels: let the grid read its own width

Two side-by-side panels (two donuts, two summary cards) fail before the page does: each half gets too narrow for its own legend while `docW` still equals `vw`.

1. Size the pair from the container, not the viewport: `grid-template-columns: repeat(auto-fit, minmax(min(340px, 100%), 1fr))` on the wrapper. It yields two columns when each can hold 340px and one column otherwise, including when an open sidebar shrinks the content.
2. Keep the minimum inside `min(340px, 100%)`. A bare `minmax(340px, 1fr)` forces a 340px item into a 330px phone container and adds a 10px overflow that was not there before.
3. Stop legend rows from wrapping: `grid-template-columns: 10px minmax(0, 1fr) auto auto` with `white-space: nowrap` on the row, `text-overflow: ellipsis` on the name column, and amounts and percentages on one line.
4. Prove both sidebar states at 834: measure the wrapper with the sidebar closed, click the topbar toggle, measure again. Closed gives 2 columns, open gives 1 with each panel at the full content width. At 390 require 1 column and panel width equal to the wrapper; at 1440 require 2.
5. Assert every legend row's `getBoundingClientRect().height` equals one line and `li.scrollWidth === li.clientWidth`, so a wrapped label cannot hide behind a passing grid count.

## Two-column layout crushed on narrow desktop (768-1023px)

A page that renders fine at 390 and 1440 can still collapse at iPad portrait (834px) when the app sidebar is docked: the 240px sidebar plus Bootstrap `col-md-*` (breaks at 768px) plus a fixed-width left rail leaves the right pane with ~140px, and CJK text then wraps to one glyph per line.

1. Reproduce at 834 with the sidebar open, not at phone or desktop widths.
2. Fix the breakpoint, not the padding: move the single-column switch from `max-width: 767px` up to `max-width: 1023.98px` so the narrow-desktop window is never a two-column dead zone.
3. Make fixed-width left rails responsive: `grid-template-columns: 340px minmax(0,1fr)` becomes `240px minmax(0,1fr)` inside the 768-1023px range, and give the rail `min-width: 0`.
4. Let non-wrapping header rows wrap: add `flex-wrap: wrap` and `min-width: 0` to the header flex row, so avatar + chip + buttons stop dictating the pane's min-content width.
5. Prove with a text-pane measurement: open the page at 834 sidebar-open and assert the message/compose column is wider than ~240px, then screenshot 390 / 834 / 1440.

## Prove the fix

Re-run the audit at every width and require `docW === vw` plus no `over > 1` outside scroll containers. Also assert the specific box that used to overflow: `form.clientWidth === form.scrollWidth`. Screenshot 390, 834 and 1440 after the change; the row-margin rule is global, so check a page that was not the original complaint.
