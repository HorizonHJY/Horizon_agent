---
name: modern-web-audit
description: Review a frontend against installed web guidelines (modern-web-guidance or Vercel UI Guidelines): scan, verify, screenshot, rank findings.
---

# Audit a frontend with modern-web-guidance

Use when the owner asks to review frontend code with the installed modern-web skill, check for outdated web patterns, or modernize a UI layer. Produces a ranked findings list; the fixes only when asked.

1. Read the installed skill before acting: `sed -n 1,80p ~/.agents/skills/modern-web-guidance/SKILL.md`. Use `legacy-scan` only for a broad, open-ended audit; for a named component use `search "<verb> <ui object>"` instead, because the scan matches only deterministic rules.

2. Scan and keep the JSON so the counts are reproducible:

```bash
cd <repo> && npx -y modern-web-guidance@latest legacy-scan frontend/src --json > /tmp/mwg-scan.json
```

Print a compact index (guide, rule, count, file:line) with a short python script; read the raw blob only when a field is unclear.

3. Verify every finding against its `keepWhen` / `dropWhen` rubric by reading the code at that file:line, and drop lookalikes. A dark-mode toggle that already writes `meta[name="theme-color"]` inside its effect is a false positive: report which findings you dropped and why.

4. Rank by what the user feels, not by rule id. A Chinese input that sends half-composed pinyin on Enter outranks a `.toSorted()` tidy-up. Give each finding file:line, the symptom in one sentence, and the shape of the fix.

5. Fix repeated patterns once. Seven inputs with the same IME bug get one helper imported at each site, never seven inline copies. Keep the existing shift/preventDefault behaviour. See `references/common-findings.md` for fixes that recur.

6. Verify with the project's own loop: unit-test the helper, run the build, then drive the real flow in a browser. Re-run `legacy-scan` on the modified files and confirm the findings are gone.

7. Disclose in the delivery reply: one bullet per guide actually applied in the vendor's format (`- **\`<id>\`**: <choice + pitfall> ("<short quote>")`), or one sentence naming what was searched when no guide applied.

## Vercel Web Interface Guidelines pass

Use this when the owner asks for a UI or layout review rather than a modern-API scan.

1. Fetch the rules fresh each run, they change:

```bash
curl -s https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md -o /tmp/wig.md
```

Read the file before reviewing; the rule list is the checklist, not memory.

2. Grep the anti-pattern classes the file names, then read each hit before reporting:

```bash
cd <repo>/frontend/src
grep -rn "outline: *none\|outline-none" --include="*.css" --include="*.jsx" .
grep -rn "transition: *all" --include="*.css" --include="*.jsx" .
grep -rn "<div[^>]*onClick" --include="*.jsx" .
grep -rn "<img" --include="*.jsx" . | grep -v "alt="
```

A modal backdrop div is not a misused button; drop hits the context justifies.

3. Capture every page the owner touched at 390 and 1440 after logging in, and assert no horizontal overflow on each:

```bash
node -e "...playwright: goto, wait 1500, console.log(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth))"
```

Save under `~/.openclaw/scratch/<topic>/` so the images can be sent as evidence.

4. Inspect the screenshots with `view_image`. The rule list checks code; layout problems (stacked headers, density, hierarchy) exist only in the images. Name the page and the block that is wrong, never "layout is bad". If a page renders blank, read `pageerror` first: `X is not defined` after a component swap is a missing import, not a layout bug; fix the import and reload before reviewing.

5. Report code findings grouped by file as `file:line - issue`, and layout findings as a separate ranked list. Do not claim to know which page the owner dislikes; name the top two candidates and ask which to fix first.

## taste-skill pass

Use for an aesthetic/taste review with the installed taste-skill plugin (design-taste-frontend) instead of a rule scan. Install it through Claude Code when missing (`claude plugin marketplace add Leonxlnx/taste-skill`, then `claude plugin install taste-skill@taste-skill`); read its own SKILL.md from `~/.claude/plugins/cache/taste-skill/taste-skill/<version>/skills/taste-skill/`.

1. Check the runtime the skill needs (Node 22+, Chrome/Chromium) before starting; the checker starts its own headless Chrome.
2. Run the PASS/WARN/FAIL checker against the live URL:

   ```bash
   node <skill>/scripts/consistency.mjs <url> --quick --widths 1440,390 --profile <tmp dir> --out <dir> --json
   ```

   It accepts remote URLs and writes `report.json` with `counts` and per-width `checks`. Section-template FAILs (`hero-screen`, `section-height`, `section-air`, `one-section`, `one-heading`, `container-edges`, `row-lines`, `split-pair`, `motion-missing`) assume a landing page and do not describe an app card or login card; say so in the report.
3. `look.mjs` accepts local files or loopback URLs only. For screenshots of a live site use `shoot.mjs --url <url> --w 1440 --out <path> --profile <tmp> --no-tiles`, then again with `--w 390`, or Playwright. Save desktop and phone PNGs.
4. The checker launches a fresh Chrome profile every run (`--profile` only names the base folder; it never reuses state), so it cannot carry cookies or localStorage. On a login-walled site it sees only the login screen; review app pages from Playwright screenshots after entering a credential-free guest mode when the site offers one (never sign in). A guest flag stored in localStorage can be set before page scripts with `context.addInitScript(() => localStorage.setItem('<key>', '1'))`; confirm `page.url()` stays on the target route. State which pages the checker covered and which were screenshot-only.
5. Never put passwords, tokens, cookies, account data, or other people's names in a committed screenshot. Commit clean pages only (for example the login screen) under `reviews/taste/shots/<site>-<date>-1440.png` and `-390.png`; keep guest screenshots with public nicknames local and say so in the limits.
6. Write the report to `reviews/taste/<site>-<date>.md`: one-line verdict naming the strongest \"generic AI page\" signal; the top 3 changes each with current / why bad / suggested fix / effort (小/中/大); checker PASS/WARN/FAIL counts and real FAILs; desktop and phone screenshot paths; limits (guest mode, checker coverage, unreviewed pages). Review one site per run and stop for feedback before the next.

## Rules

- Report the scan's coverage: roughly 20% of the corpus, deterministic rules only. Offer `search` passes for the rest.
- Never edit code the rubric tells you to keep; a dropped finding still matches the static scan.
- Keep the diff to the fix: no reformatting or opportunistic refactors alongside it.
- A finding fix that adds a helper also adds its test; the helper is the reusable part.
