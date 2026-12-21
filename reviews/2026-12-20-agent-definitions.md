# Agent Definitions — implementation evidence (2026-12-20)

Author: Codex (GPT-6).
Branch: `feat/agent-definitions`, base `origin/main` at `c211ef7`.
Review status: **UNREVIEWED — pending with parent**. No SHIP verdict is claimed.
No push, merge or deploy has been performed.

## Implemented scope

- `dashboard/definitions.json`: exactly 19 explicitly approved agent Markdown
  files, including REGISTRY, and six approved project documents.
- `/api/definitions`: whitelist index, projected OpenClaw agent metadata, MCP
  names, and projected read-only automation schedule/state fields. Sources fail
  independently; no source paths from the whitelist are included in the index.
- `/api/definitions/<id>`: dictionary lookup only, fresh reads, credential/IP
  redaction, JSON 404 for non-whitelisted IDs and traversal attempts.
- Configured/persona-only definition buttons, project documents, MCP names and
  automation sections; native scrollable/collapsible read-only dialog; escaped
  minimal Markdown rendering. Existing dashboard routes remain available.
- Loopback binding is enforced, not merely the default.

## Verification

- `python3 dashboard/test_serve.py`: **14 tests passed**. Includes 16 denied
  ID/path variants, exact whitelist, fresh file reads, missing-file errors,
  API/token/secret/password/Authorization/Bearer redaction, escaped quotes and
  unquoted multi-word credentials, IPv4/IPv6, metadata safe-fields-only,
  automation projection/timestamp variants, and independent source failures.
- `python3 -m py_compile dashboard/serve.py dashboard/test_serve.py`: passed.
- `git diff --check`: passed.
- `python3 dashboard/serve.py --host 0.0.0.0 --check`: correctly rejected with
  exit 2, before any bind.
- Real-source HTTP smoke: `/`, `/healthz`, `/api/agents`, `/api/definitions`, and
  `/api/definitions/implementer` all returned 200. Definitions index contained
  25 entries, 7 configured agents, 3 MCP names, 8 projected automations.
- Playwright / cached Chromium: **390 and 1440 CSS pixels, dark and light**;
  zero pageerror/console errors, non-empty main, no root horizontal overflow,
  every configured/persona-only card has a definition action, six project
  buttons visible, MCP and automation sections populated. Viewer primary
  action, rendered/escaped Markdown, redaction, collapse, close, Enter, Escape,
  initial close-button focus and focus-return checks passed.
- Dialog body text contrast: dark 14.20:1, light 17.64:1; muted status text:
  dark 6.85:1, light 5.93:1. Dialog remains inside both viewports and scrolls.

Screenshots and machine-readable browser result (outside repo as requested):
`/tmp/hz-agent-definitions-shots/`:

- `definitions-redacted-390-dark.png`, `definitions-redacted-390-light.png`
- `definitions-redacted-1440-dark.png`, `definitions-redacted-1440-light.png`
- `overview-{390,1440}-{dark,light}.png`
- `smoke-results.json`

The redacted-panel screenshots use a deterministic approved-ID content fixture
with fake credentials and IP addresses, processed by the actual server-side
redactor. They do not contain real secrets. Other API smoke checks above use
real sources. Browser runner: `/tmp/hz-definitions-browser-smoke.cjs`; local
fixture launcher: `/tmp/hz-definitions-browser-server.py`. These temporary
verification helpers are not runtime dependencies.

## Pending with parent / limits

- Main must spawn the dedicated visible Fable 5.1 review session and commit the
  actual verdict and P2 list here before consolidation. The implementer briefly
  launched a review session, then cancelled it after reading the latest
  `WORKFLOW.md` restriction that main alone spawns reviewers. That cancelled
  session is **not a review record** and must not be counted as approval.
- Four sibling-checkout documents are intentionally unavailable in this isolated
  `/tmp` worktree because whitelist relative paths resolve from this checkout.
  They stay listed with `size: null`; their viewer returns a clear unavailable
  state. Paths have not been broadened or remapped to bypass the whitelist.
- Only Chromium was checked; no real iPhone/PWA or screen-reader verification.
- Minimal Markdown supports headings, bold, inline/fenced code and lists, not
  full CommonMark tables/links. Raw HTML and active links are deliberately absent.
