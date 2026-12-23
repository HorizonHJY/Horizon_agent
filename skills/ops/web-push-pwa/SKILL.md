---
name: web-push-pwa
description: Use when adding PWA push/badges, fixing a home-screen icon fallback, or when an installed app keeps an old build after a deploy. Produces VAPID keys, subscribe UI, and a refresh prompt.
---

# Web push and PWA badge

Install a site as a PWA and drive its desktop icon badge with real unread counts, so a new message rings the phone while the app is closed but never while it is open.

## Before writing any backend, grep for an existing push module

Push backends are often already scaffolded and wired into the app factory. Search first, then extend instead of rewriting.

```bash
cd <repo> && ls Backend/Controller/ | grep -i push
grep -rn "notify_push\|push_bp\|VAPID" Backend/ | head
```

If a `push_controller.py` exists, read it to learn the model table, the subscribe/unsubscribe/public-key routes, and the `notify_push(username, payload)` delivery function, then only fill the gaps. Do not recreate a second subscription table.

## Generate VAPID keys with Node crypto (no pip dependency)

Python's `cryptography` and `openssl ec` both waste time; Node ships `crypto` and exports EC keys as JWK, which is the exact raw bytes VAPID wants. Write this to a temp file and run it — code-mode exec refuses `require`, so the script must be a real file.

```js
const { generateKeyPairSync } = require('crypto');
const k = generateKeyPairSync('ec', { namedCurve: 'prime256v1' });
const pub = k.publicKey.export({ format: 'jwk' });
const priv = k.privateKey.export({ format: 'jwk' });
function b64url(buf){return Buffer.from(buf).toString('base64').replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')}
function b64uToBuf(s){let p=s;const pad=(4-(p.length%4))%4;for(let i=0;i<pad;i++)p+='=';return Buffer.from(p.replace(/-/g,'+').replace(/_/g,'/'),'base64')}
const rawPub = Buffer.concat([Buffer.from([0x04]), b64uToBuf(pub.x), b64uToBuf(pub.y)]);
console.log('VAPID_PUBLIC_KEY=' + b64url(rawPub));
console.log('VAPID_PRIVATE_KEY=' + b64url(b64uToBuf(priv.d)));
```

```bash
node /tmp/gen_vapid.js
```

The public key is a 65-byte uncompressed point (0x04 || x || y); the private key is the raw 32-byte scalar `d`. Store both in the server env (`.env`, never git) plus `VAPID_SUBJECT=mailto:you@example.com`. The public key is the only one the frontend fetches via the push controller's public-key route.

## Push only when the recipient is offline

Ring the OS notification only when the user has no live socket, otherwise the phone buzzes while they read the chat. Keep it best-effort so a push failure never breaks the message path.

```python
def _push_if_offline(to_user: str, payload: dict) -> None:
    try:
        if not any(u == to_user for u in _online.values()):
            from Backend.Controller.push_controller import notify_push
            notify_push(to_user, payload)
    except Exception:
        pass
```

Call it from every notify path (chat, friend request, contact request), each with its own `title`, `body`, `url`, and a `tag` that includes both parties so the OS groups them.

## Deep-link the notification target

The payload `url` must open the exact record, not just the list page. When it carries a query parameter such as `/groups?g=<id>`, the target page must read that parameter on mount, open the record (fall back to the preview read when the detail read fails), and clear the parameter with `window.history.replaceState` so a refresh does not reopen it. Test the target URL directly in a browser; a payload the page never parses drops the user on the list.

## Exempt PWA icons from HTTP basic auth in nginx

When a site sits behind `auth_basic`, iOS fetches `apple-touch-icon.png` without credentials and silently falls back to the page-title letter ("S"). Add exact `location =` blocks that turn auth off for the icon and manifest paths, then reload.

```nginx
location = /apple-touch-icon.png { auth_basic off; }
location = /favicon.svg { auth_basic off; }
location = /manifest.webmanifest { auth_basic off; }
```

```bash
sudo cp /etc/nginx/conf.d/<site>.conf{,.bak.$(date +%Y%m%d-%H%M%S)}
sudo nginx -t && sudo systemctl reload nginx
curl -sI https://<site>/apple-touch-icon.png | head -1   # 200, not 401
```

## Badge plumbing that must line up

- sw.js: on `push`, parse `payload.unread`, call `self.navigator.setAppBadge(count)`, then `showNotification({ title, body, icon, tag, data: { url } })`. On `notificationclick`, focus an open client and navigate to `data.url` or open a new window.
- badgeClient.js: `setUnread(n)` calls `navigator.setAppBadge(n)` and also posts `{type:'SET_BADGE', count}` to the SW controller, so both the installed PWA and an open tab stay correct.
- frontend: recompute the total (`unread messages + friend requests + contact requests`) and call `setUnread(total)` in an effect on every change. The number must be the server's `unread.total`, not a guessed 0.

## An installed app keeps an old build after a deploy

A home-screen PWA can keep the old page and a cached index.html for days; the service worker does not have to cache anything for this to happen. Fix both halves.

- Serve the SPA shell with revalidation, never a long cache, while hashed assets keep their long cache:

```python
resp = send_from_directory(STATIC_DIR, 'index.html')
resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
return resp
```

- Probe the shell route used by document navigation, `/?shell=<timestamp>`, with `cache: 'no-store'`. Do not probe `/index.html`: a static-file branch may omit the shell route's no-store headers, so a proxy or webview can keep serving an old copy while detection silently fails.
- Compare the hashed `/assets/index-*.js` in that HTML with `document.querySelector('script[type="module"][src*="/assets/"]')`. Check on load, every 60 seconds, on `focus`, and when `visibilitychange` becomes visible.
- When a new build appears, refresh automatically once per build. Clear Cache API entries, call `registration.update()` on each service worker registration, then `location.replace()` to the same path and query with `_v=<buildId>` appended; a plain `location.reload()` can be answered from the webview HTTP cache.
- Store the target build id in `sessionStorage` before navigating. If the page comes back on the same build, keep the banner and do not navigate again; clear the marker only when the target build is running. This is the loop guard.
- Defer the automatic reload while the user is typing: treat a keydown within the last 10 seconds or a non-empty editable draft as typing; an autofocused empty field is not typing. Retry on the next visibilitychange/focus.
- Keep the banner and its Refresh button as a fallback. Do not unregister the service worker; push and badge delivery depend on it.
- Tell the user the fix ships in the new bundle: a user already stuck on an older build needs one manual close-and-reopen or reinstall to get this version; later deploys then refresh automatically.
- Verify the deployed shell with `curl -sI https://<site>/ | grep -i cache-control` and confirm `no-store`; confirm the banner appears when index.html names a different hash.

## Verify

- `nginx -t` passes and icon paths return 200 unauth while the root still 401.
- The frontend build passes and the public-key route returns the VAPID public key.
- The badge total the frontend computes equals the backend `/api/push`-adjacent unread endpoint, not a hardcoded value.
