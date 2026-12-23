# Starting the local dev servers (persistent)

Two exec tools exist and they are not interchangeable:

- The top-level `exec` is code-mode: it runs JavaScript and requires a `code` field. Passing `command` or `background` to it fails with "must have required properties code".
- The shell `exec` must be fetched with `catalog.search("exec")` inside code-mode, then called as `shell({ command, background: true })`.

Start servers through the shell handle; that survives the request and does not die when the call returns.

## Flask (backend, port 5100)

Inside code-mode:

```js
const [shell] = await catalog.search("exec")
await shell({
  command: "cd /Users/horizon/Horisation && exec env LOCAL_DEV=1 /opt/homebrew/bin/python3.11 -m flask --app app run --port 5100 --no-debugger --no-reload",
  background: true,
  title: "backend 5100",
})
```

Then verify it is listening before touching the page:

```bash
curl -s -o /dev/null -w '%{http_code}' 'http://localhost:5100/api/market/listings?limit=1'
```

Quote the URL in zsh — a bare `?` is glob-expanded to "no matches found". Port 5000 is taken by macOS Control Center.

## Vite (frontend, port 5199)

First repoint the proxy target 5000 -> 5100, then start it:

```js
const [shell] = await catalog.search("exec")
await shell({
  command: "cd /Users/horizon/Horisation/frontend && exec npx vite --port 5199",
  background: true,
  title: "vite 5199",
})
```

Without `--host`, plain `127.0.0.1` binds IPv6 only; `localhost` works either way.

## Headless screenshot gotcha

Signed-in pages that mount a canvas/chart component crash Playwright's headless Chromium (`Page crashed` on `page.goto` / `waitForTimeout`). This hits the dashboard `/home` and also listing detail `/market/l/<id>` when navigated directly — it is the post-login canvas render, not the browser launch or a single page. `--no-sandbox --disable-gpu --disable-dev-shm-usage` and `waitUntil: 'domcontentloaded'` do not stop it. The login page renders fine, which is how you know it is post-login. When a signed-in screenshot is blocked this way, do not loop retries: read the changed code to confirm the logic is correct, build, push, and ask the user to verify the flow on the live site.
