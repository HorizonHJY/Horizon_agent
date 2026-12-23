---
name: ios-password-autofill-login
description: Use when iPhone never offers the saved password or the site sits behind Basic Auth: ship a form login AutoFill can fill.
---

# Make a login fillable by iOS Password AutoFill

Use when the owner says the iPhone does not offer the saved password, or must paste it each time, especially in a home-screen PWA.

1. Identify the gate before touching the frontend. Fetch the site root and read the status and headers.
   `curl -sI https://<host>/ | head -5`
   A `401` with `WWW-Authenticate: Basic realm=...`, or an nginx `401 Authorization Required` page, means the password is handled by the browser's native auth dialog, not by the page. No frontend change can make AutoFill fill it; in a standalone PWA the keychain bar never appears for it.
   Check: record the exact status line and whether an HTML `<form>` exists in the served body (`curl -s https://<host>/ | grep -o '<input[^>]*password[^>]*>'` returns nothing for Basic Auth).

2. Understand the requirement before designing: iOS AutoFill keys off a real HTML form with a username field carrying `autocomplete="username"` and a password field carrying `autocomplete="current-password"`, inside a `<form method="post">` served over HTTPS. A JS-only submit with no form, `type="text"` on the password, `autocomplete="off"`, or an iframe breaks the offer.

3. Replace the gate with an app login page plus a session cookie, and keep the reverse proxy as the enforcement point. Do not leave the shared password in the page.
   - Serve `GET /api/auth/login` as HTML: `<form method="post">`, `<input name="username" autocomplete="username">`, `<input type="password" name="password" autocomplete="current-password">`, hidden `next`.
   - On success set a cookie with `HttpOnly; Secure; SameSite=Lax; Path=/` and a signed expiry (HMAC over `user:expiry`), then `303` to `next`. Restrict `next` to same-site absolute paths: reject `//`, `/\`, CR/LF/NUL, and the login path itself.
   - Verify the password with PBKDF2-SHA256 (>=600k iterations) and `hmac.compare_digest`; derive the signing key from `HMAC(secret, password_hash)` so changing the password invalidates every issued session.
   - Expose `GET /api/auth/check` returning 204/401 for nginx `auth_request`; keep it `internal` and always 401 when credentials are unset (fail closed).
   - Exempt only the exact paths `/api/auth/login`, `/api/auth/check`, `/api/auth/logout` in any app middleware; an open `/api/auth/` prefix lets unknown paths fall through to the SPA.

4. Switch nginx from `auth_basic` to `auth_request` in this order, with a backup, or the owner is locked out before the login route exists:
   1. Deploy the form login and confirm it works locally on the app port (`curl -o /dev/null -w '%{http_code}' --data 'username=...&password=...' http://127.0.0.1:<port>/api/auth/login` returns 303).
   2. Back up the vhost: `cp <conf> <conf>.bak.$(date +%s)`.
   3. Remove `auth_basic` / `auth_basic_user_file`; add `location = /api/auth/check { internal; proxy_pass http://127.0.0.1:<port>; proxy_pass_request_body off; proxy_set_header Content-Length ""; }`, a regex location `~ ^/api/auth/(login|logout)$` with `limit_req` (5r/m, burst 3), `auth_request /api/auth/check` on `/api/` and `/`, `error_page 401 = @login` on `/`, and `location @login { return 302 /api/auth/login?next=$request_uri; }`.
   4. `nginx -t` then `systemctl reload nginx`; restore the backup if the test fails.

5. Verify the whole chain with curl before reporting, no cookie then with cookie:
   - root without cookie: 302 to `/api/auth/login?next=/`
   - `/api/<data>` without cookie: 401
   - form POST: 303 and `Set-Cookie` with HttpOnly/Secure/SameSite
   - root and `/api/<data>` with the cookie: 200.

6. Tell the owner to re-add the home-screen icon after the cutover, so the old 401 state is gone, then test on the phone in a Safari tab and in the installed PWA: the form appears, the keychain offers the saved entry, and a successful submit offers to save it. A Chromium iPhone profile cannot prove AutoFill; ask for the real-device result.

## Rules

- Never keep Basic Auth as the only gate and call AutoFill a frontend bug; the native auth sheet is outside the page.
- Do not put credentials in URLs, localStorage, or logs; the login POST body is the only place the password appears.
- When the health check must pass during the transition, fall back to Basic Auth only while the old gate still exists, and log the login status code so a broken form does not pass silently.
- A token stay valid after logout is acceptable for a single-user tool only if documented; changing the password or rotating the secret is the global kill switch.
- Seed the hash from the real password value, then prove it before debugging the form. A credentials file with separate `user:` and `password:` lines breaks `${CRED#*:}` because it captures both lines; extract with `P=$(sudo sed -n 's/^password://p' <file> | head -1)` and check `verify_password(P, hash)` returns True. In curl tests pass `--data-urlencode "password=$P"`; a literal placeholder in your own command produces a false 401.
- When the login user or password changes, update the service env, every deploy or health probe that embeds either value, and the CI secret in the same pass. A probe with a hardcoded username or a stale password returns 401 after the change, which rolls back every deploy while the app itself works. Tell the owner to update the saved keychain entry as well; AutoFill keeps filling the old username otherwise.
