# AI Team — Review Summary & Current State

Last updated: 2026-12-22

This file is the team-level index. Project status and detailed decisions stay in
each project's own docs; links below point to the source of truth.

## 1. Team and model routing

The team is organized as six groups (`WORKFLOW.md`, 2026-12-22):
main 接单 → ① 需求组 → Horizon 批准 → ② 计划组 → ③ 开发组 → ④ 测试组 → ⑤ QA 组
→ ⑥ 部署组.

| Group | Role | Persona | Current model |
|---|---|---|---|
| Intake | Orchestration / chat | `main` | `deepseek/deepseek-v4-flash` |
| ① 需求组 | Requirements, iterative rounds | `agents/requirements-analyst.md` + `skills/grill-requirements` | `anthropic/claude-sonnet-4-6` |
| ② 计划组 | Planning, interface contract, dev sub-group, QA dry run | `agents/planner.md` | `anthropic/claude-fable-5-1` |
| ② 计划组 | Architecture / high-judgment review | `agents/architect.md` | `anthropic/claude-fable-5-1` |
| ② 计划组 / ④ 测试组 | Database review | `agents/database-reviewer.md` | `anthropic/claude-opus-4-7` |
| ③ 开发组 | Implementation (frontend / backend / quant / platform) | `agents/implementer.md` | `anthropic/claude-opus-5` (Codex `openai/gpt-6.1-sol` per plan difficulty when available) |
| ④ 测试组 | Code review, SHIP / DO-NOT-SHIP / ASK | `agents/code-reviewer.md` | model ≠ author (Opus 5 → Fable 5.1; Codex → Opus 5, Fable for auth/money/data/permissions) |
| ④ 测试组 | Python / security path review | `agents/python-reviewer.md`, `agents/security-reviewer.md` | `anthropic/claude-opus-5` |
| ④ 测试组 | Frontend diff review (tokens/contrast, 390/1440, motion, a11y) | `agents/frontend-reviewer.md` | `anthropic/claude-sonnet-4-6` (Fable when the author was Sonnet) |
| ④ 测试组 | Frontend taste review | `agents/taste-reviewer.md` | `anthropic/claude-fable-5-1` |
| ③ 开发组 | Data visualization (chart-only subtasks) | `agents/data-viz.md` | `anthropic/claude-opus-5` |
| ⑤ QA 组 | Acceptance against expected results | `agents/requirements-analyst.md` (Acceptance) | `anthropic/claude-sonnet-4-6` (read-only) |
| ⑤ QA 组 | Dry run / e2e, run-only | `agents/e2e-runner.md` | `anthropic/claude-opus-5` |
| ⑥ 部署组 | 发版前文档检查 + chain-check | `agents/doc-updater.md` | `anthropic/claude-sonnet-4-6` |
| ⑥ 部署组 | Merge, deploy, verify `/api/version` | `main` | `deepseek/deepseek-v4-flash` |
| 跨组 | Roster / agent-md review | `agents/agent-reviewer.md` | `anthropic/claude-fable-5-1` |
| 跨组 | Daily CTO review (21:30) | `agents/cto.md` | `anthropic/claude-fable-5-1` |

Archived 2026-12-22, no longer part of the roster: `agents/_archive/go-reviewer.md`,
`agents/_archive/go-build-resolver.md` (no Go in the current projects).

**Model-name caveat (2026-12-09).** Horizon asked for "Opus 5.5 / Sonnet 5.5 /
GPT-6.2 Sol". Those exact ids are **not declared in this Gateway**. The usable
ids are `anthropic/claude-opus-5`, `anthropic/claude-sonnet-5`,
`openai/gpt-6-astra`, and `anthropic/claude-fable-5-1`. Workflow v2 names
`openai/gpt-6.1-sol` for Codex implementation once the Codex CLI is available
(id unverified; confirm in gateway before first spawn).
Do not put 5.5 or 6.2 Sol into a spawn until the exact provider ids are
confirmed; otherwise the spawn will fail or silently route to the wrong model.

## 2. Review gate

- Every code change gets an isolated review by a model other than the author before merge (Opus 5-written → Fable 5.1; Codex-written → Opus 5, except auth / money / data / permissions go to Fable; when Fable quota is tight, Opus 5-written may use Sonnet except those four classes).
- The reviewer sees only the repo, the diff, the intent, and the constraints.
  It does not edit.
- P1 findings block the merge. P2 findings are recorded in the project log.
- A diff touching models, migrations, or raw SQL also goes to the
  database-reviewer.
- A persona or roster change goes to Fable via `agents/agent-reviewer.md`.
- A diff touching `.jsx`, `.css` or `.html` also goes to
  `agents/frontend-reviewer.md`, which runs
  `tools/frontend-review/token-lint.mjs` over the added lines. It reads code
  only; screenshots and layout measurement stay with ⑤ QA 组.
- UI changes must be rendered at 390 and 1440. Any diff touching
  `Friends.jsx` chat rendering must be opened against a conversation that
  contains a card message, or a runtime `ctx` error can ship as a white screen.

## 3. Recent review conclusions

### 2026-12-08 — Housing / landlord listings (1.0.11)

- Implementation: `ab6b918`, fixes `8315c26`.
- Sonnet: **BLOCK → PASS**. P1s: `LISTING_TYPES` / `typeLabel` were undefined
  in `Sublets.jsx`; `EMPTY_FORM` lacked `listing_type` and `lease_months`.
  Both fixed, then re-review passed.
- 12 backend tests plus 59 frontend tests and build.
- P2 recorded: server-side sublet errors still use uncoded Chinese strings;
  type filter is client-side until the feed paginates.

### 2026-12-08 — Read-only database audit (db_audit)

- Implementation: `719c415`, fixes `b92fe11`, `83a4d18`; merged `37eb0a9`.
- Sonnet: **BLOCK → PASS**. P1: `WITH ... DELETE/INSERT/UPDATE` bypassed the
  `--explain` gate. P2s: semicolons in string literals were rejected; composite
  FK coverage was checked per column; no corrupt-file test.
- Second reviewer found a WAL snapshot failed to open under Python 3.9; the
  tool now retries with `mode=ro&immutable=1`.
- 17 tests. Fable reviewed the persona: **APPROVE WITH CHANGES**, all applied.
- Persona now requires a snapshot copy, never writes production, and covers
  SQLite table rebuild, `PRAGMA foreign_keys`, single writer, WAL/busy_timeout,
  and ORM N+1.

### 2026-12-08 — What's new, then release log in System

- `251906a` + `7168711`: Home card. Sonnet **PASS WITH P2**; the three P2s
  (44px close targets, dead key, history fetch lifetime) were fixed.
- Horizon later rejected the Home notification. `2535530` + `bd769f4` moved the
  same content into System → App Version as a collapsed list. Sonnet
  **PASS WITH P2**; the `aria-controls` target was kept in the DOM when
  collapsed.
- `9a3d50e`: version card moved to the top of System Management after Horizon
  could not find it. Sonnet **PASS**.

### 2026-12-08 — Message-board zodiac badge wrap

- `1e08596`. Sonnet **PASS WITH P2**; the date was a non-shrinking sibling that
  squeezed the meta column to ~99px at 390. The date now wraps before the
  badges do. Live measurement: `pillTop == nameTop`, `wrapped=false`.

### 2026-12-08 — Friend-chat white screen (1.0.17)

- `7b53e45`. `renderMessageContent` received a `ctx` object without `t`, while
  card branches called `ctx.t()`. Entering a conversation with a card message
  threw `TypeError: a.t is not a function` and React unmounted the root.
- Sonnet **PASS**; the only call site now passes `t`. 58 frontend tests and
  build. This defect was introduced by the i18n migration and was not caught by
  dictionary/helper tests.

### 2026-12-09 — My Listings and chat `+` panel (1.0.18)

- My Listings: `86f5901` + P2 fix `00618fb`. Sonnet **PASS WITH P2**. Status
  order active → reserved → paused → sold → removed; newest/oldest toggle;
  date-only on My Listings; 390 toolbar no-wrap. P2s: `removed` count added;
  timezone constant documented. 72 tests.
- Chat `+` panel: `ab2eb4f`. Sonnet **PASS WITH P2**. The panel now expands
  upward between messages and composer; Enter no longer sends. P2: the composer
  is still a single-line input, so Enter does nothing rather than inserting a
  newline. A future textarea change is needed for true multiline.
- Meetup label `1.0.16` was a copy-only change (`见面交易` → `预约时间`); no
  code review was required.

### 2026-12-09 — Mobile rail and nav labels (1.0.19)

- `3e78013`, Fable implementation, Sonnet **PASS WITH P2**. At ≤600px the
  Market rail now sits after DailyCard and before quick access; desktop keeps
  the rail after the feature cards. The mobile rail is a horizontal
  scroll-snap strip showing about 1.61 cards, with no page-level overflow.
- Nav groups renamed: 趣玩 → 找乐子, 游戏 → 聚会小游戏, 工具 → 实用小工具;
  English Fun / Party Games / Utilities. Routes and page titles unchanged.
- P2s recorded: the Playwright check is not wired into `npm test`, the swipe
  position is measured but not asserted, and six PNGs were committed under
  `Doc/fix-shots/20261209/`.

### 2026-12-09 — Home feature polls (1.0.20)

- `9dfa8bb` + P2 fix `e8d0e94`. Fable implementation.
- Database reviewer **PASS WITH P2** (schema, partial unique indexes,
  transactions and concurrency checked); Sonnet **PASS WITH P2** (auth, vote
  integrity, UI and i18n checked). 12 backend tests, 72 frontend tests, build.
- Only `horizon` creates/closes/deletes; one active poll; three fixed options
  plus Other; one vote per user; a custom option becomes votable and counts as
  its author's vote; counts stay hidden before voting; the card collapses after
  voting and expands to results.
- P2 fixes applied: the real total is not returned before voting, and the
  submit lock is released on request failure. Remaining P2s are recorded in the
  project log (invalid option status code, admin list N+1, Unicode dedupe).

### 2026-12-09 — Security hardening, backend CI, certificate sentinel (1.0.21)

- Origin certificate renewed: `notAfter` is now 2027-03-09; the previously
  disabled `certbot-renew.timer` is enabled (next run 2026-12-10 10:03 UTC).
  A daily workflow now fails if the origin certificate has fewer than 14 days
  left or the timer is disabled.
- Passwords are stored with werkzeug scrypt hashes; legacy plaintext rows are
  re-hashed on the next successful login. The plaintext reveal endpoint is
  gone, download-db is horizon-only, and SECRET_KEY comes from env or a
  persistent `_data/secret_key` created with `O_EXCL` (multi-worker safe).
- Sonnet security review **PASS WITH P2**; Fable security review **PASS WITH
  P2**, plus a pre-existing P1: `_data/users.json.migrated` was tracked in the
  public repo with plaintext passwords for `horizon`, `fanfan0315`, `April`,
  `zwy`, and `kabi`. The file is removed from the current tree and ignored,
  but it remains in git history: those five passwords must be rotated and the
  history purge decision is still open.
- Backend pytest is now a GitHub Actions gate: 299 tests green, after fixtures
  were fixed and `_data/` is created on the runner. CI is PASS WITH P2; the
  least-privilege and cert-check timeout fixes were applied.

### 2026-12-09 — Chat pill, ModuleShell, listing photo editing (1.0.22)

- Chat new-message pill: `8624329`. Sonnet **PASS WITH P2** (clarity only).
  While reading up, incoming messages show “↓ N new messages” instead of
  force-scrolling; click jumps to the newest message. Verified at 390 with a
  card-message conversation.
- ModuleShell: `8ecac47`. Sonnet **PASS WITH P2**. Market and Tasks now share
  the toast hook, tab bar and search box; Tasks keeps a polite `role="status"`
  toast after the P2 fix. 390/1440 screenshots are visually equivalent.
- Listing photo editing: `d2abb2b` + P2 `38555e9`. Sonnet **PASS WITH P2**.
  Sellers can add/remove photos in EditModal; listing id, share URL and view
  count survive. R2 cleanup and the 3-photo limit are tested (13 backend tests).
- Item 7 was already satisfied and is **not being built**: export is PNG-only,
  the controller already filters to `active`, and the PDF export was removed.

### 2026-12-09 — Chat composer, mobile surface, PWA auto-refresh (1.0.23)

- Chat composer/background: `45d4a1c`. The `+` panel is back below the composer,
  so the input and panel move up together. Mobile chat is full-screen with a
  distinct `--chat-bg` surface and stronger border; desktop is unchanged.
  Sonnet **PASS WITH P2** (the `:has()` fallback and tablet breakpoint are
  documented).
- PWA auto-refresh: `258158f`. The app now probes `/?shell=<ts>` with
  `no-store`, detects a changed hashed entry, and refreshes once per build via
  `location.replace` with a `_v` cache-busting query. A sessionStorage guard
  prevents loops; typing/draft state defers the refresh. The banner remains a
  fallback. Sonnet **PASS WITH P2**.
- PWA real-device install verification is still pending: the browser simulation
  proves detection, one reload, no loop, typed-text safety and two deployments,
  but iOS/Android home-screen caching cannot be reproduced locally.

### 2026-12-09 — iPhone chat safe area and expired-session re-login (1.0.24)

- iPhone chat safe area: `10d46ea`. Added `viewport-fit=cover` and
  `padding-bottom: env(safe-area-inset-bottom, 0px)` to the open mobile chat
  pane, so the composer and + panel clear the home-indicator curve. Sonnet
  **PASS WITH P2**: the viewport change activates 11 previously dormant
  `env()` sites; spot-check those on a notch iPhone.
- Expired-session re-login: `869bb1a`. The session-expired modal now clears the
  stale `user` before navigating to `/login`, so `PublicOnlyRoute` no longer
  bounces back to `/home`. Sonnet **PASS** with React batching verified.

### 2026-12-09 — Clamp iPhone safe-area lift (1.0.25)

- `84fb0ef`, Fable. The mobile chat pane now uses
  `padding-bottom: min(8px, env(safe-area-inset-bottom, 0px))` instead of the
  full safe-area inset. With a simulated 34px inset the composer bottom moved
  from 810 to 836, an **8px** lift; Android inset 0 and desktop 1440 stay at 0.
  CSS-only change; no Sonnet review was run at Horizon's request. 83 frontend
  tests and build pass.

### 2026-12-09 — Pin chat under topbar for the iOS keyboard (1.0.26)

- `a7bfd4a` + `80f91ee` + `eab5bc6`. The open mobile chat pane is now
  `position: fixed` under the topbar; `useScrollLock` locks the document while
  the chat is open; `--kbh` lifts the pane. Removed the `dvh + --kbh`
  double-count and moved the 8px gap from the pane to `.fr-compose`, so the
  input sits 8px above the keyboard rather than 20px.
- Simulated iPhone: pane top stays at 60px, back button/avatar do not move,
  `scrollTo(0,200)` leaves scrollY 0, composer bottom 8px above the keyboard;
  plus panel and new-message pill still fit. Desktop 1440 unchanged.
- Sonnet **PASS WITH P2**; the `dvh` double-count P2 is fixed. The remaining
  P2 is the per-event `matchMedia()` allocation in the visualViewport handler
  and the hidden friend-reminder banner under the fixed pane.

### 2026-12-09 — Size chat pane from visualViewport (1.0.27)

- `6981517`. The fixed mobile chat pane now gets its height from
  `visualViewport.height` (`--vvh`) instead of `100vh`. On iOS, `100vh` is
  larger than the visible viewport, so the composer was pushed below the
  browser chrome and disappeared. With `--vvh`, the pane ends at the visible
  viewport bottom and the composer returns above the keyboard/home indicator.
- 83 frontend tests and build pass. Deploy/CI green; `/api/version` 1.0.27.

### 2026-12-09 — Keyboard single count, centered loading, memo UI (1.0.28)

- `36de3eb`: removed `--kbh`; the chat pane now has one source of truth,
  `--vvh = visualViewport.height`. The composer stays 8px above the keyboard,
  topbar/back/avatar stay fixed, and the loading overlay is centered in the
  visible viewport with safe-area padding and a contained pulse animation.
  Sonnet **PASS WITH P2** (horizontal visual-viewport pan remains untested).
- `0574d3e`: 备忘 → 备忘录 (nav, brand, document title, aria); due-date input
  in add/edit rows; rail/add/task rows share one grid at 390/1440. Due is
  date-only because `due_date` strings feed the Today/Tomorrow smart-view
  comparisons; time-of-day needs a backend column. Sonnet **PASS WITH P2**.
- 312 backend + 83 frontend tests and build pass. `/api/version` 1.0.28.

### 2026-12-09 — Remove chat body lock (1.0.29)

- `667df1d`: removed `useScrollLock` and the `scrollTo(0,0)` rescue from the
  open chat; the fixed pane remained. Real iPhone still showed the composer
  at the top, so this was not a fix.

### 2026-12-09 — Revert the fixed chat pane (1.0.30)

- `15c5711`: reverted the mobile chat pane to the 1.0.25 in-flow layout,
  removing fixed positioning and `--vvh`; restored `--kbh` and kept the
  composer gap at 8px. 312 backend + 83 frontend tests and build pass.
- This is a rollback to a known-visible layout, not a real-iPhone-verified
  fix; Horizon still needs to confirm the composer position.

### 2026-12-10 — Memo due time (1.0.31)

- `0cff100`: added nullable `due_time VARCHAR(5)` with an idempotent
  `BEGIN IMMEDIATE` + `PRAGMA table_info` migration; HH:MM validation (00:00–
  23:59); add/edit time inputs; same-day ordering by date then time; existing
  Today/Tomorrow date filters untouched.
- Database reviewer **PASS WITH P2** (non-SQLite missing-table path; temp
  B-tree ordering; time-only without date) and Sonnet **PASS WITH P2**
  (non-SQLite path; implicit mobile grid). 343 backend + 83 frontend tests and
  build pass. `/api/version` 1.0.31.

### 2026-12-10 — Remove custom chat keyboard sizing (1.0.32)

- `3bcbea8`: removed the `--kbh`/`--vvh` effect, fixed-pane CSS, and the extra
  pane/composer padding. The mobile chat is back to a plain in-flow pane with
  `height: 100dvh - topbar`; iOS handles the keyboard. 343 backend + 83
  frontend tests and build pass.
- This is a rollback to native layout, not a real-iPhone-verified fix; Horizon
  still needs to confirm the composer position on the phone.

### 2026-12-10 — Scroll pin removed (1.0.33)

- `41cdf9b` pinned document scroll at 0 while a chat was open. Horizon rejected
  it as the wrong fix; it was removed in 1.0.34.

### 2026-12-10 — Meetup-history chat target (1.0.34)

- `fb63d96`: removed the 1.0.33 scroll pin. `get_meetups_for_user` now adds
  `other_display` and `other_avatar` in one batched user lookup; `MarketMeetups`
  passes them to `Friends` while keeping `other_user` as the room key.
- Root cause: the data was correct (seller/buyer are usernames), but the
  frontend synthesized `display_name = username` and `avatar_url = null`, so
  the correct room looked like an account-id chat. 344 backend + 83 frontend
  tests and build pass; Sonnet PASS.

## 4. Recurring lessons

- **UI placement is a requirement.** The What's-new card and the version card
  both needed to move after shipping because the page/location/default state
  was not confirmed first. `WORKFLOW.md` now requires it.
- **Runtime rendering needs a real page check.** Dictionary parity and pure
  helper tests cannot catch a missing React context field. `Friends.jsx` chat
  changes now require a 390px card-message conversation check.
- **Model docs drifted from reality.** `WORKFLOW.md` said Codex,
  `REGISTRY.md` said Sonnet, and the gateway ran a different model. All three
  now point at `anthropic/claude-opus-5` for implementation, with Codex per
  plan difficulty once the CLI is available (workflow v2).
- **Small UI work can still break production.** The chat white screen lived for
  about six hours; the fix was one line. Prefer a real interaction check over a
  larger test count.

## 5. Current progress (live 1.0.35)

Shipped and verified:

- Home rail hot/fresh rotation: per-slot three-day no-repeat, hot downweighted by
  days on the shelf, fresh prefers the least recently shown; all visible labels
  use display names only, usernames stay route and room keys (1.0.35).
- Housing feed with tenant sublets and landlord direct rentals (1.0.11).
- Release history in System → App Version, collapsed by default, version card
  at the top (1.0.14 / 1.0.15).
- Message-board zodiac badge no longer wraps at 390 (1.0.13).
- Friend-chat white screen fixed (1.0.17).
- My Listings status/date order and date-only display (1.0.18).
- Chat `+` panel upward animation and Enter no longer sends (1.0.18).
- Mobile Market rail moved under the daily card, with a horizontal snap strip;
  nav groups renamed to 找乐子 / 聚会小游戏 / 实用小工具 (1.0.19).
- Home feature polls for signed-in members, with horizon-only creation and a
  collapsed result after voting (1.0.20).
- Password hashing with lazy migration, plaintext reveal removed, horizon-only
  DB download, persistent SECRET_KEY (1.0.21).
- Backend pytest CI gate and daily certificate-expiry/certbot-timer check
  (1.0.21).
- Chat new-message pill, shared ModuleShell, and in-place listing photo
  editing (1.0.22).
- Chat composer + panel move together, mobile chat full-screen with a distinct
  surface, and PWA auto-refresh once per new build (1.0.23).
- iPhone chat safe area and expired-session re-login fix (1.0.24).
- iPhone safe-area lift clamped to 8px (1.0.25).
- Mobile chat pinned under the topbar with page scroll locked for the iOS
  keyboard; composer 8px above the keyboard (1.0.26).
- Chat pane height sourced from `visualViewport.height`, fixing the missing
  composer below iOS browser chrome (1.0.27).
- One visualViewport keyboard source, centered loading overlay, and the
  备忘录 rename with a due-date/alignment pass (1.0.28).
- Chat body lock removed (1.0.29), then the fixed pane reverted to the 1.0.25
  in-flow layout while the real-iPhone keyboard result is confirmed (1.0.30).
- Memo due time HH:MM with date-only smart-view filters preserved (1.0.31).
- All custom chat keyboard sizing/padding removed; native in-flow layout (1.0.32).
- Scroll pin removed and meetup-history chat uses the real display name/avatar
  while the room key stays username (1.0.34).
- PWA verified working by Horizon on 2026-12-09.
- Zodiac badge optional visibility is already implemented: `zodiac_visible` on
  the user, a Profile toggle, and public responses omit the zodiac when false.

Pending / decisions:

- `AI_TEAM.md` created (this file).
- **Verify on a real installed PWA** after 1.0.23: iOS Safari home-screen and
  Android Chrome home-screen should auto-refresh after a deploy without a
  full app quit.
- **Verify the chat safe area on a notch iPhone** after 1.0.27; the composer
  should be visible above the keyboard/home indicator, the topbar/back button
  must stay put when the keyboard opens, and the other 11 `env()` sites should
  still look right.
- Password-dump exposure from `_data/users.json.migrated` is treated as test
  credentials by Horizon (2026-12-09); no rotation required. The file is
  removed from the current tree.
- Codex OAuth expires 2026-12-10; confirm renewal.
- Exact model ids for "Opus 5.5 / Sonnet 5.5 / GPT-6.2 Sol" are unresolved.
- **Not doing:** super-admin label as a wearable badge; non-product-chat Meetup
  (Horizon, 2026-12-09).

## 6. Source docs

- Horisation log: [`../Horisation/Doc/log.md`](../Horisation/Doc/log.md)
- Horisation todo: [`../Horisation/Doc/todo.md`](../Horisation/Doc/todo.md)
- Persona registry: [`agents/REGISTRY.md`](agents/REGISTRY.md)
- Workflow: [`WORKFLOW.md`](WORKFLOW.md)
