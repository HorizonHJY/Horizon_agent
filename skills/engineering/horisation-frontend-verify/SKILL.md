---
name: horisation-frontend-verify
description: Verify a Horisation (Arch Bay) frontend change with a screenshot before pushing, or diagnose a mutation that looks applied but reverts on reload, or triage a save reported broken in production but fine locally. Use when editing frontend view code, when the delivery standard needs the build plus a visual preview, or when a change does not save.
---

# Verifying a Horisation frontend change with a screenshot

Horizon's standard for any frontend-view change: run the build and send a screenshot (or recording) as evidence — never 'done' without a preview. This is the full local loop, so it is not rediscovered each time.

## Seed data when the page needs it

A result/reading page shows nothing until data exists. Seed a row straight into `_data/market.db`, then delete it in step 9:

- Write a small Python script that inserts the row. Clone the JSON of an existing complete row instead of hand-building it (`select chart_json, reading_json from bazi_readings where id=...`); a partial chart makes the page blank with `Cannot read properties of undefined (reading 'slice')`, which looks like a regression in the change under test. For a follow-up thread, insert the parent row first, then its `bazi_followups` rows.
- Run it with `LOCAL_DEV=1 /opt/homebrew/bin/python3.11 <script>`.
- Note the row id for the cleanup step.

For a browse grid or marketplace feed, seed through the API as demo accounts instead of inserting rows:

- Log in as the admin (`horizon` / `horizon`) first, because `POST /api/auth/register` is admin-only, and choose a password containing an uppercase letter — an all-lowercase one is rejected with "Password must contain at least one uppercase letter".
- Register two accounts and split the items between them: the browse feed hides the viewer's own listings, so one account leaves the grid empty and the screenshot reads "Nothing up for grabs" while `/api/market/my` lists rows.
- Post with `application/x-www-form-urlencoded`, not JSON: `create_listing` reads `request.form`, so a JSON body fails every item with "Price must be a number."
- Delete the demo rows and accounts before committing so they never reach production data.

A post-trade state (sold listing, pending review, a rated profile, wall notes, FX posts) otherwise needs two accounts and several clicks through the UI. Seed it straight into `_data/market.db` and back the file up first: `cp _data/market.db /tmp/market.db.bak.$(date +%s)`.

- `deals(id, listing_id, seller, buyer, status, created_at, closed_at)` with status `open` while both sides still owe a review, `rated` after both wrote one, `closed` after the window; set that listing's `status='sold'` in the same write.
- `reviews(deal_id, from_user, to_user, rating, tags, note, created_at)`, `tags` being a JSON array string, one row per direction.
- `profile_wall(profile_user, author, content, created_at, deleted=0)` and `fx_posts(owner_username, direction, amount, rate, method, area, note, status, created_at, updated_at)`.
- `update user set fx_qualified=1, bio='…' where username='<seller>'` to pass the FX posting gate and give the profile a signature.
- Point the seeded listings at photos from the live feed (`GET /api/market/listings`, first image URL per row); a card with the empty-image placeholder reads as a wireframe.

## Start the servers as background sessions

Start Flask (5100) and Vite (5199) as persistent background sessions via the shell exec handle — never `nohup ... &` (dies on return) and never the code-mode `exec` (rejects `command`/`background`). The exact two commands, the listen check, and the headless `/home` crash workaround are in `references/local-dev-servers.md`.

## Screenshot with Playwright

3. Playwright is installed in `frontend/node_modules`. Put the script inside `frontend/` and run it from there; a script in `/tmp` fails with `MODULE_NOT_FOUND` even when `NODE_PATH` points at the module.
4. Verify a page that needs login against the Flask server on 5100, not the Vite URL. A session cookie minted by `POST http://127.0.0.1:5100/api/auth/login` is not sent to the page at `127.0.0.1:5199`, so `/profile` bounces to `/login` and every locator times out. Run `npm run build` first (Flask serves `dist`), then open `http://127.0.0.1:5100/<route>`.
5. Log in inside the browser context so the cookie origin matches the page: `await ctx.request.post('http://127.0.0.1:5100/api/auth/login', { data: { username: 'horizon', password: 'horizon' } })` against the local DB, then navigate. Assert `page.url()` still ends with the route before interacting — the redirect to `/login` is otherwise silent. A redirect to `/home` while signed in means the route sits behind `FeatureRoute`/`RoleRoute` in `App.jsx`; switch to an account that owns the feature (`horizon` for Bill Split and Pet) instead of debugging locators that can never match. If that call returns 401, or the page still lands on `/login`, fill the form on `http://127.0.0.1:5100/login` in the same context and submit it, then navigate: repeated API logins from one process get refused while the form path still succeeds.
6. Log programmatic assertions in the script (`count()`, `innerText`, `isVisible()`, a reload that must keep the new value), then attach the screenshots. See `inspect-images`. For a toggle, assert both directions (on, then off) and record the request body with `page.on('request', r => ...)` — a control that only ever sends one value looks correct on screen and is still broken.
7. When a control is visibly present but `locator.click()` times out after 30s, click it in the page rather than debugging the locator: `page.evaluate(() => [...document.querySelectorAll('button')].find(b => b.textContent.trim().startsWith('Log Out'))?.click())`. A toast, a sticky bar or a re-render that swaps the node between the actionability check and the click all produce that timeout on a control a real user can press; assert the effect (URL change, modal count, new row) instead of the click.
8. Open Vite pages at `http://localhost:<port>`, not `127.0.0.1:<port>`, unless Vite was started with `--host 127.0.0.1`: without the flag Vite binds IPv6 `::1` and the IPv4 address returns `ECONNREFUSED`. Keep Flask pages on `127.0.0.1:5100`.

## Clean up before committing

7. Restore the proxy: `git checkout -- frontend/vite.config.js` (back to 5000).
8. Kill both background sessions, plus `pkill -f run_flask.py` and the vite command.
9. Delete the seeded row if the seed block was used.
10. Keep a dev virtualenv out of the repo. `python -m venv .venv-dev` inside the working tree leaves 355 MB that `git status` shows as one harmless-looking `??` line and `.gitignore` does not cover; create it under `/tmp` (`/opt/homebrew/bin/python3.11 -m venv /tmp/horisation-dev`) and `mv` any such directory you find to `/tmp` before committing rather than deleting it.
11. `git status --short` and `git diff --stat` before `git add`: only files this change touched may appear — never `_shots/`, a stray `package.json`, `node_modules`, the untracked review md, or a `??` directory you did not create.
12. Update the matching doc (CLAUDE.md, PRODUCT.md, Doc/ai_service.md) when routes/files/decisions changed.
13. `npm run build` in `frontend`, commit with the record in the body (`constitution/coding.md` Rule 3; not in `Doc/log.md`), push to `origin main`.
14. Report with the commit hash, the screenshots, and the deploy status. When `message` refuses the attachment with "Completion source replies cannot use the media argument", send the files through the same tool by name: `tool_call` id `openclaw:core:message` with `{action:"send", message:"<caption>", attachments:[{media:"<absolute path>"}]}`. A file under `/tmp` is rejected as outside the allowed directory, so screenshot into `~/.openclaw/scratch/<topic>/` and attach from there. When even that is unavailable, schedule a one-shot automation and prove it delivered: `openclaw cron add <name> "<send these files>" --at 1m --session current --channel whatsapp --to <number> --account main --announce --delete-after-run`, then read `deliveryStatus: delivered` from `openclaw cron runs <id>` before saying the images reached the phone.

## Confirm the shipped block on the live site, with real rows

A green deploy prove the bundle shipped, not that the block renders: production row sets differ from the local database, so a rail or feed that looks right locally can come back short or empty. A preview generated from local seed rows (`测试商品`, striped placeholder tiles, seeded demo photos) is not design evidence: regenerate it against production rows before sending, or label it as layout-only and say the content is fake.

1. Count the live rows and how many carry the field the block needs before promising the block: `curl -s https://horizonyhj.com/api/market/listings | /opt/homebrew/bin/python3.11 -c "import json,sys; d=json.load(sys.stdin); ls=d.get('listings',[]); print('total', len(ls), 'with image', len([l for l in ls if (l.get('images') or [{}])[0].get('url')]))"`. Fewer rows with the field than cards wanted means the block needs a fallback, not a promise.
2. After the run is green, drive the live page in Playwright with the form login on `https://horizonyhj.com/login` (owner credentials come from the user; never inline them in a script you commit) and assert on rendered nodes, not on the bundle hash alone.
3. Assert the count the user asked for (`page.locator('.market-rail__card').count() === 3`), that the first card's `href` points at a real `/market/l/<id>`, and `document.documentElement.scrollWidth === innerWidth` at 390; capture 390 and 1440 screenshots as the delivery evidence.
4. Render exactly the number the user named. "Just three" means three cards even when the row has room for four; do not widen the layout on your own judgement.

## Pitfall: a change looks applied, then reverts on reload

A mutation that sets local state and then calls the API can look finished while the server never heard it. The build passes because the failure is a runtime error, not a syntax error.

The concrete case: `frontend/src/api.js` exposes `get`, `post`, `put`, `delete`, `upload` — and for a long time had no `patch`. `api.patch(...)` threw a `TypeError` that the `await` swallowed, so `setState` ran, the UI updated, and a refresh reverted it.

Diagnose cheapest-first:

1. Confirm the backend persists: hit the endpoint directly with a Flask `test_client` (login, GET, mutate, GET again) or `curl`. If it works, the bug is the frontend call, not the endpoint.
2. Check `frontend/src/api.js` for the method you are calling. Missing? Add it (mirror `put`) or use `api.put` against an endpoint that accepts PUT.
3. Check the handler really sends the request — no early `return`, the right body, `await` on the right call.

## Pitfall: redesigning a control to match the endpoint's enum

An endpoint may accept more values than the screen is meant to offer. A worn badge is public by design even though the visibility endpoint also accepts `friends`; exposing every endpoint value turned a one-click wear/remove into a visibility picker and Horizon rejected the redesign.

Read the recorded decision before changing a control: the feature entry in `Doc/log.md`, `PRODUCT.md`, and the user. `grep -n "visibility" Backend/Controller/*.py` tells you what the API tolerates, not what the UI should show. When the design is binary, keep it binary: one control wears the item, and the item already displayed removes it — make the worn badge itself a button (`aria-pressed`, a visible ×) so removal is one click.

When a stored column defaults to a value no control can write (`visibility` defaults to `friends`, and no screen ever set it), treat that value as unset in the UI instead of migrating rows: read "worn" as `public` only, so the owner's view matches what a visitor gets and the first click cannot silently destroy a stored value.

Whatever the state model, send the value explicitly, store the previous value, and restore it when the response returns `ok: false`.

## Pitfall: a save reported broken in production that works locally

Never ship a speculative fix for a report you cannot reproduce; a guessed patch adds code that hides the real cause.

1. Replay the endpoint with a payload matrix, not one happy path: every enum value the form can send, empty optional fields, and each boolean combination. Run it against the local Flask server with a cookie-jar script (`/opt/homebrew/bin/python3.11`, login, `PUT`, print status and body). The one combination that returns 400 names the field that row is sending wrong.
2. Include legacy values still stored in the table. A single stale enum value makes its rows unsaveable while the rest of the page looks healthy: compare the distinct values in `GET /api/market/listings` against the validator's accepted set.
3. Read the deployed logs for that route before writing code: `sudo tail -400 /var/log/nginx/access.log | grep -E "PUT /api/market"` and `sudo journalctl -u horisation.service --since "-6h" | grep -iE "traceback|error"`. No 5xx means the request never left the browser or came back as a handled 4xx, so the fault is client-side.
4. Check production rows for state that trips client-side validation before any request is sent: a listing whose two delivery flags are both false blocks the edit form with "Pick at least one delivery option". Count such rows from the public listing feed.
5. Exercise the deployed UI with Playwright and capture the mutation: `page.on('response', ...)` filtered to the route, submit a no-op save with unchanged values, and read the toast text. This separates client from server in one run; disclose the row the no-op save touched.
6. When it still does not reproduce, report what was ruled out and ask for three specifics — which record, the exact on-screen message, whether the value persisted after a reload. Do not guess a fix from the symptom alone.

## Make a shared link preview properly

A listing or page pasted into WhatsApp, WeChat or Telegram shows a bare URL unless the first response for that URL carries Open Graph tags. The SPA cannot supply them: crawlers do not run JavaScript.

1. Add the route in `app.py` **before** the catch-all that returns `dist/index.html`, and keep it public — a crawler has no session cookie.
2. Branch on `request.headers.get('User-Agent')` against a crawler list (`WhatsApp`, `facebookexternalhit`, `Twitterbot`, `TelegramBot`, `WeChat`, `MicroMessenger`, `Slackbot`, `Discordbot`, `LinkedInBot`, `Googlebot`, `bingbot`). Crawler gets an HTML stub; every other UA gets `index.html` so the SPA keeps handling the route.
3. Emit `og:title` (title plus price), `og:description` (first ~120 characters, newlines stripped), `og:url` as an absolute URL, `og:type=product`, `og:site_name`, `product:price:amount`, and `twitter:card=summary_large_image` with matching title and description. Omit `og:image` when the row has no photo rather than pointing at a file that does not exist.
4. Give humans a `<meta http-equiv="refresh">` plus `window.location.replace` to the SPA route so a tap lands in the app; crawlers ignore both.
5. Verify with the crawler UA and with a human UA: `curl -s -A 'WhatsApp/2' http://127.0.0.1:5100/market/l/<id> | grep -i 'og:'` must show the tags, a normal UA must still return the SPA shell, and an unknown id must return 404.
6. Put a default `og:*` set on `frontend/index.html` so every other page stops previewing as a blank card.
7. When the share target is WeChat or Instagram, do not promise a preview card: those apps never render Open Graph. Deliver a rendered share image instead — title, price, first photo and a QR code pointing at the link — so the user posts a picture and the preview problem disappears.

## Re-theme a section onto the shared tokens

Move its local palette onto the shared tokens, prove no old literals survive, and re-check contrast. See `references/retheme-section.md`. Before redesigning a page, read the backend contract first — see `references/redesign-contract.md`.

## When the deploy or the push fails

- Read the failure before touching code: `gh run view <id> --log-failed`. A `curl: (22) ... 504` while the SSH action downloads its own binary is the runner's network, not the build: recover with `gh run rerun <id>` and leave the commit alone.
- A push rejected with `remote: fatal error in commit_refs_rules` is a GitHub-side error. `git fetch` to confirm the branch is only ahead, wait a few seconds, and push again; do not rewrite history for it.
- Never report success while the deploy is red: re-run or fix, then prove the live artifact changed (bundle hash in `frontend/dist/assets` matching the deployed `<script src>`, or `curl` the new route) before reporting.
- `gh run list --limit 1` straight after a push can still return the previous run, so its `success` looks like the new commit deployed while the live bundle is stale. Select the run by the commit you pushed (`gh run list --limit 3` and match the subject, or `--json headSha`), watch that id, then compare the live `<script src>` hash with `ls frontend/dist/assets`. Two different hashes mean the deploy is still pending, not that the build is wrong.
- When the owner says they cannot see a change whose run is green, prove it on production before replying: compare the live `<script src>` hash with `frontend/dist/assets`, then open the live page in Playwright and assert the changed marker is present or gone. If production matches the new bundle, report the run id and ask whether they are on a cached bundle or on a different surface that legitimately still shows the old element; re-deploying hides the real answer. For release-log placement and the missing-history proof, see `references/release-log-placement.md`.

## Pitfall: a recorded row with no edit control

"已经记录的无法编辑" is usually a missing feature, not a permission lock. Check the routes before hunting for a guard: `grep -n "route(" Backend/Controller/<area>_controller.py` showing only POST and DELETE means no edit path exists. Add PUT beside the create handler with the same validation, an `update_*` in the db module, and an edit control on the row that opens the same form prefilled (submit label switches to 保存修改). Prove it by PUT-ing a real row through the API and reverting the value, then open the form in the browser and screenshot it.

## Pitfall: a control the user says vanished

When the report is "I used to be able to do this here and now I cannot", determine whether the control was hidden or deleted before touching CSS.

1. Grep for a caller of the endpoint, not the label: `grep -rn "/rating\|/visibility\|/seen" frontend/src`. No caller at all means an earlier refactor removed the control; a caller that exists but renders conditionally means a guard or a state default hides it.
2. Confirm the endpoint still accepts the write (`grep -n "@.*route" Backend/Controller/<area>_controller.py`) and read its validation range from the source rather than from the user's memory of the scale. The tarot rating endpoint accepts 1-5, so a request for "1 to 10" is satisfied by restoring the control at the stored scale, and a change of scale is a separate migration to raise with the user.
3. Restore the control where the user looked for it, keep the neighbouring system intact, and update that row in place on success instead of reloading the page.
4. Prove it with a click: `page.on('response')` filtered to the write route, click the nth option, read the status and body, then reload and assert the value is still set. Seed a row first when the history list is empty.

## Pitfall: the same item shows twice

A repeated card or menu entry is usually a duplicated config row, not duplicated data, so prove the data first and then read the list that renders the menu.

1. Prove the dataset unique before touching rendering: load the JSON the page draws from and compare id, name and image counts (`len(ids) == len(set(ids))`). A deck of 78 rows with every id, name and img unique means the cards are not the source.
2. Check stored rows too: parse the saved payload from `_data/market.db` and assert no two entries in one record share an id.
3. Grep the nav config for the route: `grep -n "to: '/tarot'" frontend/src/nav.js`. Two identical lines render two sidebar links; delete one, then count every `to:` value for duplicates.
4. Assert the rendered count, not the file: `page.getByRole('link', { name: 'Tarot', exact: true }).count()` must be 1 at 390 and 1440, then screenshot.
5. Report what was ruled out: dataset unique, stored rows clean, config duplicated, one line removed.

## Pitfall: reading the response shape by guess

A correct feature can look broken when the assertion reads the wrong level of the payload. Dumping `d['card']` on a response shaped `{ok, cached, daily: {card, text}}` returns `None` and invites a false "broken" verdict.

1. Print the raw body before asserting: `print(raw[:600])`, then write the assertion against the path you actually saw.
2. Re-run the check after fixing the path before reporting either way; a `None` from a wrong key is not evidence of a bug.
3. Log `cached: true` on the second call when the feature is meant to hit a cache — that is the proof the second call skipped the model, and the card id matching between calls is the proof of stability.

## Pitfall: writing an API check against a guessed route prefix

Blueprints carry their own prefix, so the same kind of record lives under different roots: user reviews and walls are `/api/auth/users/<username>/reviews`, while marketplace writes sit under `/api/market/...`. A guessed `/api/users/...` falls through to the SPA and returns HTML, which surfaces as a JSON decode error instead of a 404.

1. Read the prefix before writing the check: `grep -n "Blueprint(" Backend/Controller/*.py`, then `grep -n "route(" Backend/Controller/<area>_controller.py`.
2. Make the probe tolerate HTML: read the raw body and only `json.loads` when it starts with `{`, so a wrong path reports its status instead of raising.
3. Send the body shape the handler reads: marketplace create reads `request.form`, most other writes read `get_json()`. A form body to a JSON handler returns 400 on a field that was in fact supplied.

## Verify a gated write on both sides

A write behind a qualification, a role or a confirmed counterpart looks correct while only one path is exercised.

1. Assert the denial first: the unqualified account gets 403 with the intended message, and the same check passes in the UI as a notice instead of a form.
2. Assert the allow path: the owner, or an account granted the flag, gets 201.
3. Flip the grant through its admin endpoint and repeat both calls, so the gate reads the stored flag rather than a hardcoded name list.
4. Return the flag in the auth payload and read it in the UI, so the hidden control and the refused request agree.

## Pitfall: hunting a new component by guessed class

A newly added block may carry only a generic class (`className="card mb-4"`), so `[class*=daily]` reports zero and the component looks unrendered.

1. Search by visible text first: `document.body.innerText.includes('<heading the user will see>')`, then slice around the index to read what actually rendered.
2. Give a new component a stable namespaced class (`.daily-card`) on its root when you add it, so the next verification can select it directly.
3. Treat a zero-match selector as a bad selector until the text check also comes back empty.
4. Match the copy that rendered, not the copy in the brief: this app mixes Chinese and English, so a phrase you expect in Chinese can be on screen in English (`Add a WeChat or phone number…`) and the assertion fails on a working feature. Dump `document.body.innerText` first and copy the exact string from it, or anchor on a class or a request instead of on wording.

## Pitfall: a global interaction handler eats existing behaviour

A site-wide pointer, wheel or keyboard handler makes every existing interaction the regression surface. Drag-to-scroll is the concrete case: it shipped working and immediately broke text selection, because the handler took over every press.

1. Activate only after a movement threshold (5px). Below it the press is still a click, so buttons and links keep working.
2. Before taking over a pointerdown, check the press point with `document.caretRangeFromPoint(x, y)` (fallback `caretPositionFromPoint`): when the node is a text node with non-empty content, return without touching `user-select`, `cursor` or the click, and let the browser select.
3. Skip presses inside `input, textarea, select, [contenteditable], [draggable="true"], [data-nodrag]`, inside any ancestor whose own `overflow-y` is `auto|scroll` and has content to scroll, and inside horizontal scrollers such as a filter strip. Only `pointerType` mouse and pen; touch keeps native scrolling.
4. Carry inertia from the last few move velocities, batch the scroll in `requestAnimationFrame`, decay with a friction near 0.94, stop below about 0.05 px/frame, and cancel on wheel, touchstart or keydown.
5. Block the single click that follows a real drag in the capture phase, once, so a drag across a link does not navigate.
6. Verify all four behaviours in Playwright, with a tall page and a short viewport (1200×520) so there is room to scroll: dragging an empty gutter raises `window.scrollY`; dragging across a heading leaves `scrollY` unchanged and `window.getSelection().toString().length > 0`; a click after a drag still navigates; `scrollY` keeps rising in the 400ms after release, which is the inertia proof.
7. Report the numbers, not "works now": start and end `scrollY`, selected character count, and whether the post-release sample grew.

## Pitfall: reaching a panel that only exists at the end of a flow

A component mounted only after a wizard finishes (the tarot result, a checkout step) cannot be reached by guessing containers: all 78 deck cards are in the DOM at rest, and clicking the deck stack leaves the phase unchanged.

1. Read the phase machine before scripting: `grep -n "phase ===\|setPhase(" frontend/src/pages/<Page>.jsx` lists the states and which transition renders the final panel.
2. Enter through the control the on-screen instruction names. The tarot page says to press Start; the deck stack does nothing.
3. Click the choices by accessible name, not by position: the seats carry `aria-label="Take card 1 of row 1"`, and `getByRole('button', { name: /Take card 1 of row 1/i })` advances the flow where `.tarot__card` `nth(0)` only re-clicks the deck.
4. Mock the model call (`page.route('**/api/tarot/reading', ...)`) so the panel renders without a key, but keep the draw and pick calls real: the reading id that mounts the panel comes from them.
5. When the flow still stalls, stop and report that check as not performed, naming the state it stopped in. A build pass plus a subagent's mocked run is not visual proof of the panel; ask the user to run the flow once and report what they see.

## Audit a page's mobile layout when the ask is a review

Horizon reports a page as "手机端不是很舒服" and wants findings, not edits. Deliver a ranked list backed by numbers; leave the code untouched and say so.

1. Start both servers and log in as steps 1-5 describe, then walk the real flow at 390×844 with `isMobile: true, hasTouch: true`: open the page, create a record, edit it, delete it, and reach the empty state. A screenshot of the landing state misses every control that lives at the end of a flow.
2. Measure each interactive element's `getBoundingClientRect()` and flag anything under 44×44; log `document.documentElement.scrollWidth > innerWidth` per screen; list elements where `scrollWidth > clientWidth + 1` to name what is clipped; read `getComputedStyle(el).display` to tell a hidden column from a cramped one.
3. Confirm a utility class exists before blaming the layout for it: `grep -c "\.min-w-0" frontend/src/index.css` returns 0 on this site, so `className="min-w-0"` never shrinks the flex child and a long name pushes the row's buttons past the screen edge.
4. Emulate the phone keyboard by resizing the viewport to about 508px tall and assert the submit button's bottom edge sits inside it; a modal tuned to 844px hides its primary action once the keyboard opens.
5. Compare one screen each from Market and Sublets at 390 and record whether the page under review uses the shared `Modal`, `ConfirmDialog`, chips and the `--tap-min` rule or its own Bootstrap markup. A page that diverges is the finding, not a taste question.
6. Shoot 390, 834 and 1440 for the same control: a column behind `d-none d-md-table-cell` is invisible to phone users, which is a defect when the field is the address they need while travelling.
7. Report in P0/P1/P2, each item giving the symptom in one sentence, the evidence (screenshot file, measured number, `file:line`) and a one-line fix; close with the single change that removes the most problems. Three findings that hold beat ten that do not, and the first item names the one fix worth doing before the rest.

## Rules

- Never edit a source file by code-mode `read` then `write`: `read` truncates past its line/byte limit and `write` of that truncated text silently erases the file tail (a 2578-line Market.jsx came back 1121 lines). Edit with a shell `exec` running a Python heredoc that uses `pathlib.read_text` / `str.replace` / `write_text`, and verify with `wc -l <file>` against `git show HEAD:<file> | wc -l`. If the file shrank, restore with `git checkout HEAD -- <file>` and redo the edit via the heredoc.
- Before shipping a link that opens a private page, prove the logged-out path: open the link in a fresh browser context, capture the `/login?next=...` URL it lands on, then open that URL in a second fresh context, sign in, and assert the record name rather than `/home`. Router state alone is not enough — an in-app browser hands over the visible URL, not the state. See `deep-link-through-auth` for the full carrier and the two-session proof.
- When a control needs a precondition (a photo, a selected row), keep it enabled and name the missing step on click, inline near the field; a disabled button with no explanation reads as broken and never teaches the user what to do.
- Before handing over any page a stranger can open, read it as a stranger and fix what you find yourself: list what each audience sees (guest, friend, owner), delete fields that leak internals (the login handle shown as @username, a joined date, a type description nobody asked for), and add the one line a visitor wants (a short bio, a price, a next step). Raising these before delivery is part of the job; waiting for Horizon to spot them is a missed review.
- Give the owner a link to their own public page from the page they edit. Editing and viewing were separate places with no path between them, so the public profile was reachable only by typing the URL; put a “View public profile” link beside the identity block and an item in the avatar menu.
- When two sections of one page read as the same screen, the switch is the problem, not the content: replace loose pills with a segmented control (active segment on the surface colour, heavier weight), add one line naming what the current section holds ("共 3 天 · 8 个安排" / "记一笔，自动算清谁该给谁"), and put a hairline before the content. Screenshot both states at 390.
- When a record page's header stacks more than three rows before the content (title, counts, access chips, a share-code box, tabs), compress to three: title plus a one-line meta that carries the code and a copy action, one row of avatars for access, then the tabs. Move member names and the add-member control into the members tab; a full-width share-code box is the row to remove first.
- Restore debug port edits before commit; they must never land in the diff.
- Before shipping a flow that hands one member's data to another (contact request, share, invite), check the source fields can be empty: most accounts here have no phone or WeChat, so approving a contact request shared an empty card and both sides assumed the other had the details. Warn at the approving action, return an explicit empty flag (`no_contact: true`) from the write endpoint instead of a bare success, and prompt on the profile until the fields are filled.
- `_shots/` is a temporary screenshot dir and is never committed.
- After adding a component usage, register `page.on('pageerror')` and `page.on('console')` before the first navigation, then assert the opened record still has body text. A blank page with `X is not defined` is either a missing import or a prop the component uses without destructuring it; `npm run build` passes because esbuild resolves neither, so the failure exists only at render. Check the import list and the component's parameter list (`{ bill, onRefresh, showToast }`): passing the prop at the call site does nothing until it is declared. Rebuild, reopen the record, and screenshot the record, not the list. See `debug-blank-page`.
- Wrapping an existing JSX block in a condition means stripping that block's own outer braces: a body starting `{listings.length === 0 ? (` under `{show && (` fails the build with `Expected "}" but found "."` until it becomes a bare `listings.length === 0 ? (`. Run `npm run build` immediately after a string-splice edit and reopen the page before asserting.
- Build a friend or participant picker as a small panel under the input that filters as you type: a native `<datalist>` stays closed on iOS Safari and needs a double click on desktop. Put `onMouseDown={e => e.preventDefault()}` on each option so the tap is not swallowed by the input's blur, and keep Enter plus the add button working.
- A room-based page needs one cookie jar per player: create the room and add the other players with separate `curl -c <name>.txt` jars against `127.0.0.1:5100`, take the code from the create response, then open the UI as the host. The start control stays disabled below the minimum player count, so seat every player before the screenshot run.
- A fresh result page has no data to show — seed before you screenshot.
- When a change does not save (state updates then reverts on reload), test the backend endpoint first, then check `api.js` for the method — do not assume a backend bug before both.
- A 401 from a `curl` API check is usually the request's own password, not the route: put the real demo password in the `-d` body, because a masked `***` in the command is sent literally and the server sees it. Retry with the local `horizon`/`horizon` account and require `Login successful` before debugging the endpoint or concluding the session guard is broken.
- When a badge or pill drops to its own line beside a name, measure before editing: log `getBoundingClientRect().top` for the name, the badge and the right-side timestamp at 390. A non-shrinking timestamp sibling can leave the meta column about 99px wide; move the timestamp into the same flex row with `margin-left:auto` so only the timestamp wraps, then assert `Math.abs(pill.top - name.top) <= 6` at 390 and 1440.

Tablet spill and disclosure checks: see `references/overflow-audit.md` and `references/disclosure-and-move.md`.
- Fix that with a modifier class on the offending element, never by relaxing the shared class: `.badge-pill` is reused by filter chips, where wrapping splits the × icon from its label and breaks category names mid-word.
- Before restructuring a grid because the cards feel cramped, read the real numbers: log the row's own column classes and `document.querySelector('.market-card').getBoundingClientRect().width` at 390 and 834. Counting rendered cards answers nothing — a two-listing database reports two per row at every breakpoint. Then prototype the proposed layout in the loaded page with `page.addStyleTag({ content: '...' })` and screenshot it before touching source: a full-width card whose image keeps a square aspect fills the phone screen and pushes the title and price out of view, so the change reads worse than the cramped version it was meant to fix.
- Give paired actions in one row one button shape: the same class, min-height and padding. An outline button beside a bare text link sits at a different height and Horizon reports the row as misaligned; keep the destructive one in the danger variant with its icon, and drop a duplicated primary action (an add button inside the empty state plus the one in the footer) so only one control offers it.
- Keep both buttons as direct children of the flex row. A wrapper `<div>` around one of them (a danger group) blocks its `flex: 1`, so the pair measures 161/131 instead of splitting the row; remove the wrapper, then assert equality with `getBoundingClientRect().width` on both before screenshotting.
- When a terse request names a control but not the page (`添加改成横的`, `种类加一个休闲`), name the page and control back before editing. The same label exists on several surfaces here (Market categories, travel entry types, member add), and building the wrong one costs a deploy plus a correction round; check the latest screenshot and the page last touched, then state which page you are changing in the reply.
- On a profile, collapse the listing grid behind a count and a 展开 toggle so reviews and the wall sit above the fold; keep the two as separate sections. Reviews are trade trust and the wall is social, so merging them blurs what a line means and pollutes the rating, which Horizon accepted after the trade-off was named.
- A quarter-hour time field cannot rely on `<input type="time" step="900">`: iOS ignores the step and still lists every minute. Use two selects (hour 00–23, minute 00/15/30/45) and assert the minute option list holds exactly four entries before screenshotting.
- With more than about eight choices on a phone, use a native `<select>` instead of a horizontally scrolling chip strip: the chip row hides options off-screen and the user must swipe to discover them. Keep chips for a short set of mutually exclusive filters.
- When the ask changes a layout direction (左右改上下), prove it with geometry rather than a look: log `boundingBox()` for both blocks and require the second's `y` to reach the first's bottom (`c1.y >= c0.y + c0.height - 2`) at 390 and 1440, then screenshot. Replace the grid wrappers with a single `d-flex flex-column gap-3` container so the stacking holds at every width instead of only under `md`.
- When a control moves from one tab to another, delete the old block and the state or request that only fed it (an unused `friends` fetch), then assert the old tab's text no longer carries its heading while the new tab does. Placeholder text is not in `innerText`, so check a heading or the input's `placeholder` attribute.
- Adding a field to a table that already has rows (a category, a flag, a colour): additive column migration in the db module's init, serialise with a default, accept and coerce it in every controller that writes the table, share the allowed list with one frontend module, then backfill production through the API after the deploy. See `references/field-add-and-backfill.md`.
- When adding a settlement handshake (payer marks paid, receiver confirms, owner closes) or locking a ledger once it closes: derive the transfer list, authorize before writing any row, close in one transaction, and prove the 403/409 paths. When a derived balance is questioned, print its formula beside the cards and make each card open its components (已付 / 应分摊 / 应收付 plus every signed expense), then assert the rows sum to the card. See `references/settlement-handshake.md`.

When the owner asks to restore one part of a recent UI change while keeping the rest, follow `references/partial-ui-rollback.md`.
