---
name: deep-link-through-auth
description: Use when a shared deep link into a private page loses its target after login: carry the destination, return to path+query, and prove it in a browser.
---

# Keep a deep link alive through login

A link like `/bill-split?join=ABC123`, `/fun/undercover?code=XYZ` or `/u/name` sits behind an auth guard. The guard sends an anonymous visitor to the login page; the login page then navigates to a fixed home, so the recipient loses the link. Fix the carrier, then prove the whole path in a browser.

1. Reproduce first: open the deep link in a fresh browser context, sign in, and record where you land. A fix read only in code is not a fix.

2. Put the destination in the login URL, not only in router state. State dies when an in-app browser (Instagram, WeChat, Facebook) hands its visible URL to an external browser; the query string is what crosses that boundary.

```jsx
const next = encodeURIComponent(location.pathname + location.search)
if (!user) return <Navigate to={`/login?next=${next}`} state={{ from: location }} replace />
```

Apply the same `next` to every redirect that reaches `/login` (private guard, public page guard, API-driven bounce). One missed redirect is the one the user will hit.

3. After every successful auth path — password login, guest entry, signup — read `next` first, then fall back to state:

```js
const nextParam = new URLSearchParams(location.search).get('next')
const from = location.state?.from
const target = nextParam || (from ? `${from.pathname || ''}${from.search || ''}${from.hash || ''}` : '')
navigate(target || '/home', { replace: true })
```

Keep `search`: the query string is what makes the page open the right record. Returning to the path alone lands on the right route with nothing selected. Do not decode manually — `useNavigate` accepts the encoded path. When an already signed-in user opens `/login?next=...`, redirect them to `next` rather than `/home`.

4. Make the destination page's loader run on mount and after login, not only on a hard reload. It reads the query once, loads the record, and may strip the query with `history.replaceState`; that is correct as long as it runs again on the fresh mount.

5. Verify the path in two sessions — the second is the in-app browser hand-off, and it is the case that fails when the destination lives only in state:

```js
// session A: open the link signed out, capture the login URL it lands on
const a = await browser.newContext()
const pa = await a.newPage()
await pa.goto(BASE + '/bill-split?join=ABC123')
const loginUrl = pa.url()   // expect /login?next=%2Fbill-split%3Fjoin%3DABC123

// session B: a fresh context opens that URL, exactly as "open in external browser" does
const c = await browser.newContext()
const q = await c.newPage()
await q.goto(loginUrl)
await q.locator('input').first().fill(user)
await q.locator('input[type=password]').fill(pass)
await q.getByRole('button', { name: /Sign In/i }).click()
await q.waitForTimeout(2500)
// assert URL is /bill-split AND the record name is visible
```

A URL check alone passes when the page opened empty, so assert a marker from the loaded record. If session A's URL is a bare `/login`, another redirect won the race; find it and add `next` there.

6. Repeat the fix in the signup handler and in guest entry; they are separate code paths and usually carry the same hardcoded home.

7. Report which link classes now survive (bills, rooms, profiles, plans) and attach the post-login screenshot, not the login screen.

## Rules

- On a session-expired 401, clear the stale signed-in user before navigating to `/login`; a guard that still sees `user` redirects back to home and the login form never appears. Call the normal logout path (or set user null) then navigate, and verify the form renders.
- Never hardcode the post-auth destination in more than one place; route it through one helper so signup and login cannot drift.
- When a share path is server-rendered for crawler meta (a short `/t/<id>` style URL), add the matching client route that forwards to the real page. The guard never runs if the SPA has no route and the catch-all sends the visitor home.
- Keep the destination in the URL query (`?next=`), with router state only as a same-session fallback; a referrer header is missing behind proxies and after a refresh.
- When the guard bounces a signed-out visitor to login on a public route, the same return still applies; do not special-case it.
