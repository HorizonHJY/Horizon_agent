# Disclosure controls and moved blocks

Use when a list or log collapses behind a toggle, or when a feature moves from one surface to another.

## Collapsible version/release log

- Keep the element named by `aria-controls` mounted in both states: wrap the empty and populated branches in one container with the id, so a screen reader never gets a dangling reference.
- Default the list collapsed and use a real `<button>` with `aria-expanded` plus a down/up chevron; put the count in the label so the user knows there is something to open.
- Prove it in the browser: `aria-expanded` starts `false`, the `aria-controls` target exists before the click, clicking flips it to `true`, and the first list row names the running version. Repeat at 390 and 1440.

## Moving a feature to another surface

- Delete the old component, helper, tests and i18n keys, plus any state or request only it used; then `grep -rn` the removed names before building.
- Assert the old surface no longer renders the feature (`document.querySelector('[data-testid="old-block"]') === null`) and the new surface does, at 390 and 1440.
