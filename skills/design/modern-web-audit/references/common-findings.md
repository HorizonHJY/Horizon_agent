# Findings that recur in React frontends

Each entry: the symptom, the fix, and the check that proves it.

## IME-safe Enter (highest value on Chinese-language products)

Symptom: pressing Enter to confirm a pinyin candidate sends the half-composed text, because the keydown that confirms a composition still fires on the input.

Fix: one shared helper, imported at every text input that submits on Enter.

```js
// frontend/src/lib/enterSubmit.js
export function isImeEnter(e) {
  return Boolean(e?.nativeEvent?.isComposing || e?.isComposing || e?.keyCode === 229)
}
```

`keyCode === 229` (VK_PROCESSKEY) is not redundant with `isComposing`: WebKit delivers the confirming Enter after `compositionend`, so `isComposing` is already false at that moment.

Usage: `if (e.key === 'Enter' && !isImeEnter(e)) { ... }`, leaving any `shiftKey` and `preventDefault` behaviour untouched.

Check: a node unit test with three fake events (plain, `isComposing: true`, `keyCode: 229`) plus one real browser pass asserting that plain Enter still sends and the other two do not.

## Shallow copy before sort

Symptom: `[...arr].sort()` or `arr.slice().sort()` allocates a copy to avoid mutation, then reads as if it mutates.

Fix: `arr.toSorted(compareFn)`, `toReversed()`, `findLast()`, `findLastIndex()` where the rubric applies.

Skip when the array is not an Array (Set, NodeList, FileList), when holes matter (`.toSorted()` fills them), or when the build target predates ES2023.

Check: build passes and the list order is unchanged in the running page.

## Admin-entered passwords

Symptom: Chrome offers to save or autofill the admin's own credential into a field that sets another account's password.

Fix: `autoComplete="new-password"` on that input; leave real sign-in fields at `current-password`.

## What the static scan gets wrong

- A theme toggle that already writes `<meta name="theme-color">` inside its effect is reported as missing that write. Read the lines below the flagged one before believing it.
- Vendor or generated code, and deliberate fallbacks, match the patterns but are out of scope; drop them and say so.

## Layout fixes that recur

### A header grows one row per feature

Symptom: every new status line (counts, share code, member list) becomes its own band, so five stacked rows push the first real row below the fold.

Fix: cap the header at three bands: title plus one subtitle line that carries the counts and the share code inline; one accessory row with avatars only and a 管理 link that switches to the detail tab; then the tabs. Check in a 390×844 viewport that the first content row is visible without scrolling.

### Paired actions with different shapes

Symptom: one action is an outline button and its neighbour is a bare text link, so the pair sits at different heights and reads as unrelated.

Fix: one class for both, with equal `min-height`, padding and font size; primary for add, danger for delete; drop decorative vertical rules between them. Check `boundingBox().height` for each and require equality.

### The empty state repeats the footer action

Symptom: an empty card shows 添加 and the footer strip shows 添加 again, so one screen offers the same action twice.

Fix: keep the footer action, which exists in every state, and leave the empty state with text only.
