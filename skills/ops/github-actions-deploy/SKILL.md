---
name: github-actions-deploy
description: Use when authoring or fixing a GitHub Actions CI/CD workflow that deploys to EC2 behind Cloudflare. Captures env scoping across jobs and targeted cache purge.
---

# GitHub Actions deploy workflow

Author a deploy workflow that runs only on main, serializes runs, guards before touching the server, and purges cache only after a green smoke test.

## Scope env to where the step lives

A step script that reads an environment variable crashes with KeyError or empty value when the variable was set in a different job. GitHub Actions does not propagate a job-level env block to other jobs. Define the variable at workflow level (visible to all jobs) or in the consuming step's own env block, and prefer the step level so its value sits next to the code that uses it.

## Incremental deploy: one detect job, conditional steps

Split the workflow into a small detect-changes job that emits outputs and a deploy job that reads them. Put a paths filter on the workflow (frontend/** and backend/** branches) so doc-only pushes skip entirely. In detect-changes, compare against the previous commit (git diff --name-only HEAD^ HEAD) and set frontend_changed / backend_changed outputs. The deploy job gates each build/restart step on those outputs so a frontend-only change never rebuilds the venv or restarts the backend, and vice versa. Never let a frontend-only push restart the backend service. A manual workflow_dispatch with no diff between HEAD^ and HEAD skips the deploy job entirely, so re-testing a pipeline fix (including purge) needs a real file change, not an empty re-run.

## When the purge step fails, triage before editing code

A purge step that crashes reads two different ways. Cloudflare returns HTTP 4xx when the token or id is wrong, which surfaces as urllib.error.HTTPError / "request failed"; it returns 200 with success:false when the request is well-formed but the zone/token combination is rejected. Check, in order: the id is the zone id from that zone's Overview, not the account id; the token has Zone → Cache Purge → Edit permission scoped to that specific zone; the endpoint is /zones/$ZONE/purge_cache (zone level, not /accounts). A missing environment variable in the purge step is a separate KeyError — the variable was scoped to another job (see the scoping rule), not a Cloudflare problem.

## Purge cache only after the smoke test passes

Put the purge step behind an if condition on the deploy or smoke step's outcome so a failed deploy never clears good cache. When the smoke test passes, still confirm the purge step itself succeeded before reporting the run green: a purge crash leaves the deploy reported failure with code already live. Call POST /zones/$ZONE/purge_cache with a files array, at most 30 URLs per call, chunking when needed. Derive the URL list from rsync --itemize-changes output so only changed files are purged, and skip any /api/ path.

## Keep runs serial

Set concurrency with a repo-scoped group and cancel-in-progress false so two pushes queue instead of racing each other and the server.

## Guard and recover before shipping

Run a preflight guard over SSH that asserts the database file exists and has rows, snapshot a backup before replacing files, health-check the service after deploy, and on failure restore the snapshot and restart. Never rsync --delete into a directory holding .env, credentials, or the SQLite database; those are gitignored and must be excluded or left out of the sync tree entirely.

## The health probe must log in as the app's user

Treat the probe's username as a credential, not a constant. Read it from the same environment variable or secret the app reads, and set that variable at workflow level so the probe step sees it. A probe that hardcodes the old Basic Auth name keeps passing while nginx still has `auth_basic`, then fails with 401 on every run after the gate moves to `auth_request`; the fallback also stops working, the loop runs to timeout and the deploy rolls back with green-looking code. Reproduce the probe's exact login POST against the deployed host before pushing the workflow change.

Fail the probe on 500/503 instead of falling through to the fallback path, and echo the login status code so a broken hash, missing `.env`, or unconfigured secret is visible in the run log.

A deploy is done only when the run conclusion is success and the live version endpoint returns the new sha. A failed or rolled-back run is a failure to report in the same turn, not a note to verify later.

A PR merged from another session may not bump the release file that feeds the version endpoint. The run then reports success while the endpoint still names the previous sha, and the app keeps showing a pending-deploy or update banner even though the new code is live. Read the release file at the merge commit before reporting; when it still names the old sha, bump it, deploy again, and re-check the endpoint. To prove which bundle is actually served without logging in, compare the hashed entry script: build the merge commit, read the asset name from `dist/index.html` (`grep -o 'assets/index-[A-Za-z0-9_-]*\.js'`), and grep the live root for the same name. A match proves that build is live even while the version endpoint is stale; a mismatch means the deploy did not replace the bundle.

## Secrets

Store every credential as a GitHub Actions secret (EC2_SSH_KEY, CLOUDFLARE_PURGE_TOKEN, CLOUDFLARE_ZONE_ID, and any Basic Auth password used by the health check) and reference it only as a secrets expression. Never echo a secret in a log or write it to a file.

## Show a maintenance page while the service restarts

A deploy that restarts gunicorn briefly returns 502 from nginx; users see Bad Gateway and an installed PWA shows the same. Turn upstream 502/503/504 into a branded 503 page at the proxy, before the app.

- In the proxied `location /`, add `proxy_intercept_errors on;`.
- At server level: `error_page 502 503 504 =503 /maintenance.html;`.
- Add a public location: `location = /maintenance.html { root /usr/share/nginx/html; add_header Cache-Control "no-store, no-cache, must-revalidate" always; add_header Retry-After 20 always; }`. Keep it public when the app must navigate to it; `internal` blocks that.
- Put the page at `/usr/share/nginx/html/maintenance.html`; keep it self-contained (inline CSS/JS), mobile viewport, safe-area padding, a Retry button, and a 20-second auto-reload.
- Test without touching production: add a temporary server on `127.0.0.1:8088` that proxies to a dead port and uses the same `error_page`; `curl -s -o /tmp/m.html -w "%{http_code}" http://127.0.0.1:8088/` must print 503 and the page must contain the maintenance copy. Remove the temp block and reload.
- `sudo nginx -t` before every reload; back up the site config first. Cloudflare passes a 503 HTML through; a bare 502 may be replaced by the edge's own error page.
- An already-open app does not navigate; its API calls return 503 and the UI may show a bare status. In the frontend fetch wrapper, check `res.status === 503` before parsing and `window.location.assign('/maintenance.html?from=app')`. The query bypasses a stale Cloudflare entry for the bare path; verify with `curl -s -o /dev/null -w '%{http_code}' 'https://host/maintenance.html?v=1'`. Installed PWAs see the same page because it is a normal navigation; after the service returns, the auto-reload or Retry button loads the new build. This does not depend on the service worker.

## Keep the test command runnable on the CI Node version

The runner's Node version is not the developer's. `node --test 'src/**/__tests__/*.test.js'` works on Node 22+ because `node --test` expands the glob itself, but Node 20 passes the quoted string literally and fails with `Could not find '...'`. List the test files explicitly, or set the workflow `node-version` to the version the command needs, and run that exact command locally before pushing. Read a failed run with `gh run view <id> --log-failed` before changing application code.

## Keep workflow-only pushes out of production deploy
Add `.github/**` to the deploy workflow's `paths-ignore`. Without it, a push that only edits a test workflow triggers a full production deploy even though no app code changed; with it, the test workflow still runs and the deploy job is skipped. Verify with `gh run list --limit 3`: the new test run appears, the deploy run does not.

## Prepare gitignored runtime directories on a fresh runner
A fresh checkout has no `_data/`, `uploads/`, or other gitignored runtime directories. Create them before any `init_db()` or schema step (`mkdir -p _data`), or the runner fails with `unable to open database file`. Replay the exact step order from a fresh clone locally before pushing the workflow.
