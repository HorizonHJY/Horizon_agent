# tools/frontend-review

Mechanical checks for `agents/frontend-reviewer.md`. Node 22+, no dependencies,
read-only: nothing here writes to the repo it inspects.

## token-lint.mjs

Finds colours that paint around the design tokens.

```sh
# a PR's added lines (the review mode)
node tools/frontend-review/token-lint.mjs --repo ../Horisation \
  --tokens frontend/src/index.css --base 26f5a4c

# whole files, to size up existing debt
node tools/frontend-review/token-lint.mjs --repo ../Horisation \
  --tokens frontend/src/index.css --all frontend/src/pages/Groups.css

node --test tools/frontend-review/          # 32 checks
```

| Flag | What |
|---|---|
| `--tokens <file>` | CSS holding the `:root` / `[data-theme="dark"]` custom properties. Required. Repeat or comma-separate when the theme spans several files; a later file wins. |
| `--base <ref>` | `git diff --unified=0 <ref>...HEAD`; only added `.css/.jsx/.js/.html` lines are reported. |
| `--repo <dir>` | Repository to run git in. Default: cwd. |
| `--all [files]` | Scan whole files. With no files, every file the diff touches. |
| `--json` | Machine-readable findings. |

Exit status: `1` when anything is P1, `0` when clean or P2-only, `2` on a usage
error (including a `--base` that starts with `-`, so a ref can never reach git
as a flag).

A `/* token-lint-allow: why */` comment — `// token-lint-allow: why` in JS/JSX —
suppresses its own line and the next one. **The reason is enforced**: a bare
`token-lint-allow` suppresses nothing and is itself reported as P2
`allow-without-reason`, so an exception nobody justified cannot pass as one.

### What it checks

1. **Colour literals** — hex (3/4/6/8 digits), `rgb()`, `rgba()`, `hsl()`,
   `hsla()`, and CSS colour names inside a colour property's value. Each is
   compared to every palette token by **CIEDE2000**; under ΔE 6 the report names
   the token to use.
2. **Undefined `var()`** — a custom property defined nowhere, so its fallback is
   what actually renders. This is the bug Horisation's `8423f11` fixed: three
   powder blues hid behind `var(--accent-link, #6b9cdb)` and
   `var(--primary, #0d6efd)`. Only a **colour** property can paint the wrong
   colour, so that is the only case that blocks; an undefined `--text-sm`,
   `--card-h` or `--stack-y` is a missing size and reports as P2
   `unresolved-var`. A property declared in any CSS file in the same diff, or
   scoped inside a component, counts as defined.
3. **Bootstrap colour classes** — `btn-primary`, `bg-info` and friends paint
   Bootstrap's own palette. Skipped when the theme restyles that class.
4. **Contrast** — when one rule sets both a foreground and a background that
   resolve to concrete colours, in light and in dark, against WCAG AA (4.5:1,
   or 3:1 for text ≥ 24 px / bold ≥ 18.66 px).

### Severity, and why it is shaped this way

P1 is reserved for a colour that is an **accent decision**: the rule's selector
(CSS) or the line (JSX) names a link, button, badge, chip, nav or CTA. A blue
inside an SVG scene — `stopColor`, `fill`, `stroke` — or on a `.wc-cloud` is
artwork and reports as P2 with "confirm it is illustration". Without that gate
the tool blocked Horisation PR #32, which restored a weather card whose clouds
are legitimately blue-grey.

A blue hue (200–240°) outside the tokens is reported on its measurements, not on
a story about which colour a project retired: on a branch whose own `--accent`
is still blue, the finding says so and asks you to check the literal against the
palette instead of assuming it is stray.

Also deliberately not P1:

- a literal that is the **value of a custom property** — defining a token is
  where literals belong;
- a literal in the fallback slot of a token that **is** defined, which never
  renders (`dead-fallback`, P2);
- a `//` comment naming a dropped colour — comments are stripped from `.js`/
  `.jsx` before scanning, so the note explaining why `#6b9cdb` was dropped is
  not read as a use of it;
- a three- or four-digit hex outside a colour property — `href="#add"` and
  `id="bad"` are fragment ids. Six and eight digits are kept wherever they
  appear, so a JSX `const fill = night ? '#3a4660' : '#e9eef5'` is still seen.

### Known limits

- Component-scoped properties (`.bazi { --bz-ink: … }`) count as defined but are
  not part of the palette, so they never appear as a ΔE suggestion.
- The cascade is modelled only one step: a `[data-theme="dark"] <sel>` rule's
  declarations are applied before the dark contrast pass. Media queries,
  specificity and import order are not modelled, so a contrast finding on a pair
  overridden elsewhere is possible — read the code before keeping it.
- Contrast is skipped when the background is translucent or comes from a token
  this file cannot resolve; a gradient uses its first stop and says so.
- Layout, motion, focus and accessible names are **not** checked here. They are
  grep steps in `agents/frontend-reviewer.md`, and anything needing real pixels
  belongs to ⑤ QA 组.
- Only the files in the diff are read, so a property defined in a CSS file the
  branch did not touch and that is not a `--tokens` file still reads as
  undefined. Pass that file to `--tokens` as well.

### Validated against (2026-12-22)

| Case | Expected | Result |
|---|---|---|
| Horisation `8423f11^`, `--all` on the 11 files that commit touched | reports `#6b9cdb`, `#0d6efd`, undefined `--accent-link` / `--primary` | all reported; P1 on the undefined vars and the white-on-`#6b9cdb` pairs |
| Horisation `8423f11` | those are gone | every P1 on those sites gone; 4 deliberately-kept journal blues remain as P2 |
| Horisation PR #32 (`26f5a4c...077c089`) | SHIP or P2 only | P1 0 · P2 56, exit 0 |
| A branch adding `color:#3b82f6` to a button | P1 | P1 at `BadPanel.jsx:9`, exit 1 |
| A branch changing `:root --accent` only | ASK | lint clean; the token-definition grep flags it for ASK |
