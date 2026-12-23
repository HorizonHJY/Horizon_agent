---
name: mobile-form-controls
description: Use when a phone control or chat composer misbehaves: pickers, datalist, chips, buttons, iOS keyboard pan, safe-area. Verify at 390 and on the real phone.
---

# Fix a mobile form control

Use when the owner says a picker, chip row, or button pair feels wrong on the phone, or when a native control behaves differently on iOS than on desktop.

1. Reproduce at 390 first: sign in with Playwright, open the page, screenshot. If a page goes blank after a tap or a component swap, stop treating it as layout and use `debug-blank-page`: capture the console after the action, read which component unmounted, and check both the import list and the component's parameter list. A prop the parent passes is still undefined inside the component until it is destructured, and one undefined identifier unmounts the whole tree.

2. Keep `<input type="time">` when the owner wants the iOS wheel. The wheel ignores `step` and offers every minute; that is expected, and the two-select pair it replaced feels like a form. Use two selects only when the owner explicitly asks for fixed 15-minute steps on a desktop form.
   Check: `await p.locator('input[type=time]').count()` is 1 and the field accepts an arbitrary minute.

3. When one time plus a length is the real input, keep the native time field and add a duration select generated for every half hour up to 12 (`Array.from({ length: 24 }, (_, i) => (i + 1) * 30)`), then compute the end with minutes-since-midnight and show the resulting `HH:MM – HH:MM` under the row. A hand-picked duration list misses real values like a six-hour drive.
   Check: the option texts include `6 小时`, start `09:00` plus `2 小时` renders `09:00 – 11:00`, and changing the start to `10:00` renders `10:00 – 12:00`.

4. Replace `<datalist>` with a real panel. iOS barely opens the native suggestion list and the field has no affordance. Use an input, a toggle button, and an absolutely positioned list of option buttons; filter by the typed text. Put `onMouseDown={e => e.preventDefault()}` on each option so the field does not blur before the tap lands.
   Check: the option count matches the filtered list and tapping one fills the input.

5. Choose the control by list length. Two to five mutually exclusive filters can be chips; a fixed enum longer than about six becomes a native `<select>` so the phone opens its own picker instead of making the user swipe a hidden row.
   Check: option texts match the source list in order.

6. Make a button pair share the row. Both buttons must be direct children of the flex row with `flex: 1`; a wrapper around one button becomes its own flex item and the widths diverge even when they look close.
   Check: `boundingBox().width` of both is equal within 1px, not merely visually similar.

7. Keep one primary action per surface. If an empty state already says “点击下方添加”, do not render a second add button inside it.

8. Set `min-height: 44px` on touch controls under `@media (pointer: coarse)`; a 30px chip passes a desktop click and fails a thumb.

9. Verify before reporting: screenshot 390, assert `document.documentElement.scrollWidth === innerWidth`, then run the project build. Attach the post-change screenshot, not the old one.

10. Seed `<input type="datetime-local">` from local wall time, never `toISOString().slice(0, 16)`: that string is UTC and the field shows a time offset by the timezone. Build it from `getFullYear/getMonth/getDate/getHours/getMinutes` with zero padding, and convert to ISO only on submit. Check: the default is now + 1 hour on the local clock, and the min/max bounds match it.

11. Centre a full-screen loading overlay on the visible viewport, not with `inset: 0`. `inset: 0` covers the layout viewport, which includes the keyboard and browser chrome on iOS. Set the overlay's `top/left/width/height` from `visualViewport` and pad with `max(24px, env(safe-area-inset-*))`; keep the animation inside a fixed-size box and sample frames to prove it never leaves that box.
   Check: on a 390 phone with a simulated keyboard the card centre is the visible centre, and the animation stays inside its box at every sampled frame.

12. Check the platform before changing layout. `interactive-widget=resizes-content` is a Chromium feature; Safari on iOS drops it as an unknown value. Add it because it fixes Android at no cost, but never report it as the iOS fix.
   Check: `curl -s https://<host>/ | grep -o '<meta name="viewport"[^>]*>'` shows the attribute in the served HTML, and Android Chrome keeps the topbar at y=0 with the keyboard open.

12b. On iOS the layout viewport does not resize for the keyboard: a pane sized `100dvh` stays full height and Safari pans the document, which clips the chat header and leaves a gap above the keyboard. Measure before touching CSS: log `innerHeight`, `visualViewport.height`, `visualViewport.offsetTop`, `scrollY`, and the pane/composer rects with the keyboard closed and open.
   Check: with the keyboard open `innerHeight - visualViewport.height` is roughly the keyboard height and `scrollY` or `offsetTop` is non-zero; that is panning, not resizing.

12d. When a screenshot is the only evidence, measure it instead of describing it. Sample the bottom rows with Pillow and group the RGB values: the page background (for example 246,245,240) and the surface (255,255,255) separate into bands, so the band's height and which side of the composer it sits on are exact numbers. A background-coloured strip whose height equals the topbar is the document scrolled or offset, not a composer that grew.
   Check: state the band's pixel height, colour, and the topbar height it matches before naming a cause.

12e. When the app cannot be opened locally (login wall, no Playwright browsers), reproduce the geometry with a static harness: serve the real stylesheet with a minimal topbar/main/pane/header/messages/composer DOM, then load it in installed Chrome headless (`--headless=new --window-size=390,844 --virtual-time-budget=3000 --dump-dom`) and have the page write `getBoundingClientRect()` for the pane and composer into the DOM. This proves whether the gap exists in CSS or only in the keyboard state machine.
   Check: the printed rects show the pane bottom equal to the viewport bottom at rest; a deficit there is a CSS gap, not a state bug.

12c. For that case pin the pane to the visible rectangle while the keyboard is open on phone widths. Set `--vv-top` from `visualViewport.offsetTop` and `--vv-h` from `visualViewport.height` on resize/scroll through `requestAnimationFrame`; add a body class that makes the pane `position: fixed` with those values; lock the document with `overflow: hidden; overscroll-behavior: none`; pad the chat header by `env(safe-area-inset-top)`; remove the class and variables on cleanup. Keep the `100dvh` rule as the no-JS fallback. Treat the change as a keyboard only when `Math.abs(visualViewport.scale - 1) <= 0.01` and a keyboard is actually present: compare the live visual viewport against a baseline recorded while the composer was not focused (height plus offsetTop), and require focus inside the composer. `innerHeight - visualViewport.height > 100` alone never fires in a home-screen PWA, so detection built on it leaves the pane unpinned and the fix silently does nothing. Give the pinned pane `z-index` above the topbar (100 when the topbar is 99) and use one breakpoint value in every related rule, so the frame where focus is lost cannot flash the topbar over the pane.
   Check on the real iPhone with the app installed: the chat header sits below the status bar, the composer bottom meets the keyboard, dragging the message list does not reveal the page behind, and closing the keyboard, rotating, and relaunching the PWA restore the normal layout. Do not call it fixed from a Chromium iPhone profile.

12f. Reset the pan on the open→closed edge, not only on unmount. iOS often leaves the document scrolled by exactly the topbar height after the keyboard closes, so a background-coloured strip as tall as the topbar stays under the composer and the chat header stays clipped. When the keyboard state flips from open to closed, remove the pinned class and `--vv-top`/`--vv-h`, then scroll to 0 once inside `requestAnimationFrame`; guard the callback with `!document.body.classList.contains('kb-open')` so a fast re-open is not yanked back, and cancel that rAF in the effect cleanup so leaving the page cannot scroll the next one.
   Check: after sending a message and dismissing the keyboard, the composer's bottom edge meets the viewport bottom, the header is visible, and opening the keyboard again does not jump.

13. Prove a phone chat change with a full E2E, not a component unit test. Use a Playwright iPhone viewport with mocked auth/friends/socket data, open a real conversation with a card message, override `VisualViewport.prototype` to simulate keyboard height, and measure the composer, back button, topbar and `scrollY` with the keyboard closed and open. Include the plus panel and new-message pill.
   Check: the back button and topbar stay at the same y, `scrollY` stays 0, the composer stays 8px above the keyboard, and the page has no horizontal overflow. A Chromium iPhone profile is only a regression check; it does not prove iOS native keyboard behavior. Confirm on a real iPhone or add the diagnostic overlay before reporting the fix as verified.

## Rules

- When a page has a left rail and a main list, give both headers the same vertical rhythm and reuse one grid for add rows and task rows; measure the mark/text x edges at 390 and 1440 and assert no horizontal overflow.
- Put the chat action panel above the composer, not below it. With the panel after the composer, opening it lifts the input by the full panel height, which the owner read as the input jumping up the screen; above the composer the input stays pinned and only the message column shrinks. Bottom-align the clipped content and lift the menu about 10px on open so it reveals upward from the + button.
- On a notch iPhone keep `viewport-fit=cover` and let the chat pane fill the safe area. Do not stack a manual bottom gap on both the pane and the composer: iOS already keeps the composer above the home indicator, and the extra padding lifts it too far. Add padding only when the real device shows the composer under the indicator.
- Keep an iOS chat pane in normal flow while the keyboard is closed. Size it with `100dvh - topbar`, not `100vh`: `100vh` includes browser chrome and can put the composer below the visible bottom. Put the 8px gap on the composer and do not subtract a separate keyboard height (`--kbh`) on top. Pinning the pane with `position: fixed` and a full-height value while ignoring `visualViewport` is what pushed the composer to the top and hid the header; pin only with the `visualViewport` values from step 12c and lock the document at the same time. Verify on the real device; if that is not possible, add a temporary diagnostic overlay showing `innerHeight`, `visualViewport.height`, `offsetTop`, `scrollY`, and the pane/composer rects before changing the layout again.
- Before any keyboard math, read the focused input's computed font-size. Below 16px iOS zooms the page on focus, `visualViewport.scale` becomes greater than 1, and every `scale`-guarded pinning branch is skipped, so the keyboard fix silently does nothing; fix the font first and retest. A programmatic `focus()` on open also applies a `:has(:focus-within)` layout without a keyboard, so a topbar that disappears on open can be focus-mode CSS, not a pan.
- Count every shipped attempt at the same device-only defect; after two, stop stacking CSS and add the diagnostic overlay instead of a third layout change. Revert to the last known-visible layout if the overlay is not possible, and do not call the fix verified from a simulator.
- Hiding the topbar and sidebar while the composer is focused removes the white bar but does not stop the page pan; inspect the chat header's top edge and the composer-to-keyboard gap before calling it fixed.
- After two failed attempts at a device-only layout defect, subtract instead of adding: remove focus-mode CSS, fixed-height assumptions and extra padding, set the focused input to at least 16px, then retest with the keyboard-state diagnostic. The fix that finally worked removed layers; each added layer had made the symptom look unfixable.
- State which layer is proven when reporting: the attribute is in the markup, the CSS rule applied, or the keyboard actually changed the viewport. When the running model cannot see images, hand the screenshot to a vision-capable agent and ask for element positions and the gap, not a general impression; sample the image's row colours with Pillow as well, so the band heights are numbers.
- Keep the labels in the product's language; a control swap must not change the copy.
- When adding HH:MM to a date-only field that drives Today/Tomorrow/week filters, add a separate time column and keep the date string for comparisons; a datetime in the date field silently drops rows from those views.
- Adding an option means updating the source list and any startup seed or backfill, not only the JSX; a new value missing from the seed never reaches production.
- When two pages render the same control, extract one component and use it in both; do not fork the markup.
- When filters and actions together take more than one row, collapse the filters into one button that shows the current filter and count and opens a bottom sheet, and make the actions equal icon-only buttons; at 390, check that the first result card starts higher than before.
