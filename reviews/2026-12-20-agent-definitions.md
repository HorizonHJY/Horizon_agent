# Agent Definitions — implementation evidence (2026-12-20)

Author: Codex (`gpt-6.1-sol`).
Branch: `feat/agent-definitions`, base `origin/main` at `c211ef7`.
Review status: reviewed by Fable 5.1 (claude-fable-5-1), read-only, no files
edited. `f351e38`: **PASS WITH P2**, no P1. Delta `f351e38..894d263`:
**PASS WITH P2**, no P1 (P2 #1/#4/#5/#6 fixed; P2 #2/#3 remain open, plus one
new P2 below). No push, merge or deploy had been performed by the implementer.
Reviewer verdicts and P2 list are recorded in this file.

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

- `python3 dashboard/test_serve.py`: **16 tests passed**. Includes 16 denied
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

Both the overview and redacted-panel screenshots were taken against the fixture
server. The redacted panels use a deterministic approved-ID content fixture
with fake credentials and IP addresses, processed by the actual server-side
redactor. They do not contain real secrets. Other API smoke checks above use
real sources. Browser runner: `/tmp/hz-definitions-browser-smoke.cjs`; local
fixture launcher: `/tmp/hz-definitions-browser-server.py`. These temporary
verification helpers are not runtime dependencies.

## Pending / limits

- The implementer briefly launched a review session, then cancelled it after
  reading the latest `WORKFLOW.md` restriction that main alone spawns
  reviewers. That cancelled session is **not a review record** and must not be
  counted as approval. Main spawned the actual reviews recorded above.
- Four sibling-checkout documents are intentionally unavailable in this isolated
  `/tmp` worktree because whitelist relative paths resolve from this checkout.
  They stay listed with `size: null`; their viewer returns a clear unavailable
  state. Paths have not been broadened or remapped to bypass the whitelist.
- Only Chromium was checked; no real iPhone/PWA or screen-reader verification.
- Minimal Markdown supports headings, bold, inline/fenced code and lists, not
  full CommonMark tables/links. Raw HTML and active links are deliberately absent.


## P2 follow-up to the Fable 5.1 review of f351e38

Author model: `gpt-6.1-sol`. Delta review: Fable 5.1 (claude-fable-5-1) —
**PASS WITH P2**, no P1.

- Extended assignment redaction to bare, hyphenated and camelCase credential
  names, case-insensitively with word boundaries; retained suffix matching.
  Added Slack xoxa/xoxb/xoxp, AWS AKIA IDs and github_pat token-prefix redaction.
  Two new regression tests cover every requested name/prefix and negative
  boundary cases.
- Rendered leading Markdown YAML frontmatter as escaped monospace preformatted
  content. Changed the viewer chrome heading to h2, preserving aria-labelledby.
- Corrected the author model and identified all overview screenshots as fixture
  captures. Added root __pycache__/ ignore; no generated bytecode is staged.

Follow-up verification: all 16 Python tests passed, Python compilation and
`git diff --check` passed. The Chromium 390/1440 × dark/light matrix was rerun
with leading YAML containing escaped script markup and an apiKey fixture:
frontmatter is a first-child pre block, its credential is masked, its script
cannot execute, and the viewer title is h2 with aria-labelledby preserved.
Existing viewer interactions, focus/keyboard, overflow and contrast checks still
pass, with zero pageerror/console errors. New fixture-server artifacts:
`/tmp/hz-agent-definitions-shots/p2-definitions-redacted-{390,1440}-{dark,light}.png`,
`p2-overview-{390,1440}-{dark,light}.png` and `p2-smoke-results.json`.
