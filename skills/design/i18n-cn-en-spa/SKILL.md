---
name: i18n-cn-en-spa
description: Use when adding a CN/EN switch to a React app: pick Context vs i18next, persist it, migrate each page fully (tabs, filters, sections), guard with key-parity CI.
---

# CN/EN switch for a React app

Use when one visible switch must change every string between Chinese and English and the choice must survive reloads, devices, and notifications.

## Choose the architecture

- Two languages, no SSR, small team: a custom React Context + typed dictionary. Copy the shape of the app's existing ThemeProvider. No new dependency.
- Plurals, ICU messages, or many locales: use react-i18next or FormatJS/react-intl. Do not hand-roll plural rules.
- Never use a plain module variable as the only state: components do not re-render when it changes.

## Remember the preference

- Source priority: server user.lang (logged-in truth, also for push/email) > localStorage (first paint) > navigator.language > en.
- Read localStorage synchronously in the Provider initializer. Waiting for the API flashes the wrong language on first paint.
- The switch writes localStorage immediately and PATCHes the server when signed in; sign-out keeps the device preference.
- Store the language on the user row; render push and email at send time from that column. Do not hard-code notifications in one language.
- Put the switch in the topbar (globe + CN/EN) and in account settings; show the same control on login/register.

## Strings and server errors

- Keep dictionaries in namespaces; call `t('key', params)`. Both languages must have identical key sets and placeholders.
- When main and a feature branch both add dictionary keys, merge main into the feature branch before finishing and keep both namespaces; resolve conflicts by union, then run key parity. Dropping one side silently removes another page's translations.
- Bind `t` in the same function that calls it: `const { t } = useI18n()`. A hook in a sibling component does not cover it; the missing binding throws `t is not defined` only on the branch that renders that component, so build and unit tests pass while that role gets a blank page.
> Server errors return a stable `code` plus params; the client maps the code to `t()`. Do not use Accept-Language for app error text.
- After a bulk `t()` sweep, grep each imported i18n helper name against local `const`/`function` declarations in the same file. A local `pick`, `t`, or `lang` silently shadows the import, and the page breaks only when that action calls it; the dictionary test and the build stay green. Run the route DOM smoke and the page's primary interaction in both languages before merge.
- Server errors return a stable `code` plus params; the client maps the code to `t()`. Do not use Accept-Language for app error text.
- When a backend route adds a new error `code` (a new `_err('CODE', ...)` call), add its en and zh text to the dictionary in the same change; a test that enumerates backend error codes fails the build and deploy workflow otherwise, while backend pytest stays green.
- A template key built from a runtime slug (`t(`farm.${slug}`)`) can land on a parameterized dictionary entry (`farm.plot` = "Plot {n}") with no params and render the literal placeholder; the dictionary static scan cannot see template keys. Route non-crop slugs to fixed unparameterized keys, and make the route smoke assert that no visible text matches /\{\w+\}/.
- Never translate user-generated content. Format dates and numbers with Intl using the selected locale.

## Treat a switch request as page-level

- The switch is not done when nav and topbar flip. Tabs, filter labels, section headers, buttons, empty states, toasts, confirm dialogs, and form validation on every visible page must flip too.
- When the owner says the switch only changed the sidebar, do not defend the shell phase: inventory the named page and migrate it end to end.
- When a filter bar is migrated, verify every chip stays in its semantic group: condition (new/used) must not render inside delivery, and the active-filter count must include all groups; a CJK ratchet cannot see wrong grouping.
- Shell-only is acceptable only as a gated foundation. Report it as a foundation PR and name the pages still untranslated; never call it the language switch being finished.
- Zero CJK lines is not proof of a translated page: hardcoded English UI is the common residue. Run the bare-English lint and toggle both languages before calling it done.

## Cover shared widgets and AI copy

- Inventory the shared widgets the page renders (notification banner, shelf rail, weather card), not only the page file; a page is not translated while one of those children still shows the other language.
- Map backend display strings such as weather conditions, category labels, level names, and XP/streak labels by stable code or a small family map. Keep raw text only as a fallback, and inspect both language screenshots for leftovers; the CJK ratchet cannot see backend copy.
- Make AI answers follow the language of the question, not the UI. Put the rule in the shared scope document and in every follow-up system prompt, then ask one English question after deploy and read the answer.
- Write the requirement into the repo's product/agent docs and a short checklist for future pages. A one-off migration does not make new pages comply.

## Plan a page before translating it

- Inventory the page first: count unique UI strings per file and classify each as UI copy, enum, or user content. Do this before estimating; a Market-sized page runs 300+ strings and 500 edit points.
- Translate enums by stable code (`market.enum.condition.new`), never by their display text. Store codes in the database; when legacy rows hold display text, keep a legacy text→code map for reads and map on write.
- Resolve backend bilingual rows with one helper (`pick(row, lang)`: `label_zh` for zh, `label` for en, fall back to `label` when the localized field is empty). Make the localized field required on admin create/update; otherwise new rows silently fall back and the page looks half-translated.
- Keep user content out of the dictionary: listing titles, descriptions, usernames, chat, and review notes render as authored in both languages.
- Put cross-page words (`Close`, `Cancel`, `Delete`, `Loading…`) under `common.*`; namespace the rest by page (`market.tabs`, `market.filters`).
- Reject auto-extraction frameworks when the app already has typed keys and parity tests: they mistake user content and stored Chinese labels for UI copy and produce colliding keys.
- Add plural keys as `x_one`/`x_other` and normalize them to `x` in key-parity tests; select with `Intl.PluralRules`, and keep Chinese on the base key.

- A plural-aware lookup keys off `count`, not a display variable. A call that passes only `n` (`t('x', { n })`) resolves the base key and ships the wrong form or a bare key; pass `count` alongside every display number (`t('x', { n, count: n })`). Make the dict test evaluate each `t()` call with a dummy `count` so a missing one fails the build, and after a sweep call `translate('en', key, { count: 2 })` directly for every plural family and read the string. A green suite can still ship a raw key.
- A translation sweep must not change wire values. Rating tags, category codes, and any value sent to the server or stored in the database keep their original code even when the visible text moves into the dictionary; diff those constants explicitly and spot-check one write in each direction.

## Migrate in order

1. Shell first: Provider, switch, `html lang`, nav/topbar/auth screens. Never report the switch as complete after this step.
2. Then one page per commit/PR: Market, Friends (plus push), Profile/Settings, Groups, Travel/Bill, AI pages, the rest. Split a large page into foundation (enums/shared components), browse/detail, then forms/export so each PR is reviewable. For a batch spanning several pages, commit each finished page separately. If the run stops before the batch ends (model quota or output limit), keep those page commits and commit the remaining edits as a `wip(i18n): ...` commit; resume from that branch instead of restarting from main. A single giant run loses work when the runner rejects long output.
3. In each migrated page remove the old mixed accents: in CN drop English subtitles, in EN drop Chinese, except an explicit allowlist (brand/mood/tarot names).
4. Gate the switch to the owner until every page is migrated. A half-migrated UI is worse than one language.
5. CI checks: key parity, placeholder parity, no missing-key literal in `t()`, and a per-file CJK line-count ratchet with a `{"default": N, "files": {...}}` budget. Lower each file's budget when you migrate it; raise one only with a written reason in the PR. Add an opt-in English lint for migrated files: a CJK ratchet cannot catch hardcoded English, so flag bare JSX text and English `placeholder|title|aria-label` values. Fail the build on any.
- Treat a new feature on an already-migrated page as a translation change, not a budget exception: add en/zh keys for every new label and keep or lower the file's CJK budget. A raised budget is a P1; prove the new surface in EN mode with a screenshot before merge, because a localized page can still regress when a fresh component hardcodes one language.
6. Add a backend test that counts responses returning `error` without a `code` on the migrated endpoints and fails above a fixed budget; neither the CJK ratchet nor the JSX lint sees English error strings returned by the API.

## Verify

- Toggle on every migrated page; reload and confirm the choice persists; sign in on a second device and confirm the server value wins.
- After deploy, sign in as the gated user (`canSwitch` true), load the shell at 390 and 1440, and read the browser console. The switch renders only for that user, so other-role tests and screenshots cannot catch its runtime errors; a blank page here is a missing binding, not CSS.
- Check 390 and 1440 in both languages; no text overflow.
- Treat a static HTML harness that imports the built CSS as a color/spacing check only, not live evidence. After deploy, open the real route as a signed-in user, assert the expected classes/translations, and read `getComputedStyle` for badge/color changes; a mocked harness can pass while the live page shows stale data or a missing modifier.
- Run a mocked browser smoke test per migrated page: visit each tab in both languages, assert no missing-key markers, assert sentinel UI words flip while listing titles stay unchanged, then toggle the switch without reload.
- Open every write path, not only browse: render each form, dialog, and submit branch, then read the console. A pre-existing undefined guard (for example `sub` instead of `submitting`) throws only when that branch mounts, so a browse-only smoke test misses it.
- When asserting language from `document.body.innerText`, exclude `.visually-hidden` and `aria-hidden` text; screen-reader-only strings can duplicate a visible count and look like a translation bug that is not there.
- Trigger one server error and one push; both must use the selected language.
- For a mobile share card, render the PNG on the server and let the client only fetch, preview, download, or share it; remove the client html2canvas/PDF path instead of keeping two renderers. This avoids phone CPU, font and CORS stalls; see `share-card-export` for the endpoint, cache and share flow.
- If a page still renders export client-side, await `document.fonts.load(text)` and `document.fonts.ready` before html2canvas or print, and add a Chinese-capable font; inspect the rendered file for tofu.
- Keep export file names, layout, and stored values unchanged; format dates with the selected-locale formatter instead of a hard-coded `en-US`.
