---
name: debug-blank-page
description: Use when a page or tab goes blank after a change, tap, or deploy: capture console and network, fix the render error or stale asset hash, prove at two viewports.
---

# Find why a page went blank

A blank screen after one interaction is a render error that unmounted the tree, not a CSS problem. The error is logged around the action that triggered it, so reproduce the action and read the logs after it.

1. Reproduce at the viewport the user reported, and at 390. Sign in with Playwright, navigate, and screenshot. A blank page has `document.body.innerText.length === 0` or only the app shell.
   Check: `await p.evaluate(() => document.body.innerText.length)`.

2. Attach listeners before the failing action, not after:

```js
const logs = []
p.on('pageerror', e => logs.push('PAGEERROR: ' + e.message))
p.on('console', m => logs.push(m.type() + ': ' + m.text()))
// navigate, open the page, then click the tab, button or row that blanks it
const before = logs.length
await p.getByRole('button', { name: /成员/ }).first().click()
await p.waitForTimeout(1200)
console.log(logs.slice(before).slice(-8))
```

Read the last entries: React prints `The above error occurred in the <X> component` and the real error, usually `Y is not defined` or `Cannot read properties of undefined`. Keep warnings about duplicate keys out of the excerpt; they are not the cause.

3. Locate the identifier in three places: the import list, the component's parameter list, and the scope that uses it. A prop the parent passes is still undefined inside the component until it is destructured (`{ bill, onRefresh, showToast }`) or read as `props.showToast`; passing it at the call site changes nothing on its own.

4. Fix the declaration, then rebuild and repeat the same interaction at the reported viewport and 390. Assert the body text length is non-zero and a marker from the page is present (a record name, a tab label, a row), not only that the URL stayed put.
   Check: `bodyLen` above 0 and `.member-chip` (or the page's own selector) count above 0.

5. Report the component, the undefined identifier, where it should have been declared, and the two-viewport proof with a screenshot of the repaired screen.

## Rules

- When a call to an imported helper behaves like a different function (a translation call fires an API request, arguments arrive wrong), look for a local `const`/`function` with the same name in that file; the local declaration shadows the import and the fault appears only when that action runs. Grep every imported name in the file before reading the stack.
- After the fix, add a route DOM smoke (load the route at 390 and 1440, assert no pageerror and a non-empty root) and an interaction test for the exact action that blanked the page. Key-parity and unit tests do not execute the screen. If the app has no ErrorBoundary, add one so a render error shows a readable fallback and an error id instead of a white page.
- A page that blanks after one specific tap has the fault inside that screen's component; do not rebuild the router or the whole app first. Reproduce at 390 as well as the width the user named: when both blank, it is one component fault, not a responsive bug, so report that and fix the component instead of debugging tablet CSS.
- If the page is blank on a hard load, read the console for a module-level error instead; the same rule about undeclared identifiers applies.
- A page that goes blank right after a deploy is usually a stale HTML shell: compare the asset hashes requested in the server access log with the current `index.html`. If old hashed `/assets/*` requests returned 200 `text/html`, the SPA fallback served `index.html` as JavaScript; fix nginx with `try_files $uri =404` for `/assets/` and `Cache-Control: no-store` on `index.html`, then verify the old asset returns 404 and the current asset returns 200; behind login, mint a session cookie with the app's own token issuer on the host and send it in the request header, because an unauthenticated request only proves the redirect.
- When the stack points into a minified bundle (`index-XXXX.js:212:9476`), print the slice around that column before guessing: `lines=open('dist/assets/index-XXXX.js').read().split('\n'); ln=lines[211]; print(ln[9476-400:9476+400])`. The component, its hook destructuring, and the failing JSX attribute appear in that slice; match a literal key or label to the source file.
- When the error is `X.t is not a function` (or any `X.<name> is not a function`), treat it as a missing method on a context or prop object, not a missing import: find the helper that calls `ctx.t(...)`, list every `ctx.*` it reads, and compare that list with the object literal at the call site. Add the missing function (usually the active i18n `t`) and reopen the same screen without reloading.
- Reproduce as the role whose permissions render the component. A component that returns null for other roles never executes the faulty line, so a logged-out or non-owner check passes while the owner sees a blank page.
- When the blank page appears only in a dev session you seeded, inspect the newest record the page opens by default before touching the component. A hand-written fixture missing fields (a chart JSON without `pillars`, a reading without `reading_json`) crashes on `.slice` or `.map` and looks exactly like a code bug. Copy a real row's JSON into the fixture, reload, and only then treat it as a component fault.
- After fixing, run the same interaction again without a reload; a fix that only works after refresh hides a stale-state problem.
