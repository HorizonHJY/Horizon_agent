---
name: remotion-promo-render
description: Use when asked to produce or re-cut a promo video of a web product from its real pages: capture, still-QA each beat, encode 1080p.
---

# Remotion promo render

Build a product promo from the product's own pages, not mock UI. Work in a scratch dir (`~/video/<product>/`); never write video code into the product repo.

## Storyboard before capture

Before writing a shot, confirm the feature it shows actually exists in the code: grep the page file for the feature's trigger words, and cut or rewrite any shot whose claim does not match. A shot that scripts a feature the product lacks (a price sort, a map view, a funnel chart) gets cut in review and wastes the round-trip.

1. Build the beat sheet from what shipped, not from memory: `cd <repo> && git log --since="<date of the previous cut>" --pretty=format:"%ad %h %s" --date=format:"%m-%d"`, then group the subjects into areas (market, sublets, fx, home, tarot, profile, interaction). Send that grouped list first; the owner reads it, says it is right, and then asks for the 分镜 — writing shots before he has approved the grouping wastes the whole sheet.
2. Number every shot with its second range and make the ranges sum exactly to the target length. Name the sequence that is this cut's focus (the newest area) so the edit spends its longest beats there.
3. One action per shot: a control pressed, a value changed, a page arriving. A shot describing two things reads as a slideshow and gets cut in the edit anyway.
4. Say which shots need a second account (mark sold, mutual review, a message) so demo users are seeded before capture, and which shots need a state the product only reaches by a flow rather than a URL.
5. Close with only the decisions that block capture — spoken language, music source, final length — and name the shots you would drop to hit a shorter length. Open questions at the end stall the job; a stated trade-off gets a one-word answer.

## Steps

1. Copy a working scaffold and install its pinned deps:
   `cp -R ~/.agents/skills/video-shotcraft/template ~/video/<product>/app && cd $_ && npm install --no-audit --no-fund`
   Keep every `@remotion/*` package at the scaffold's version. Installing another `@remotion/*` package at a newer version makes the renderer abort with `Version mismatch` and refuse to render.

2. Capture the real pages with Playwright at 1920×1080, `deviceScaleFactor: 2`, full page, plus element cutouts and a `layout.json` of bboxes. Start from `templates/capture.cjs` (copy it next to a `node_modules` that has `playwright`, e.g. the product's `frontend/` dir, and run it as `.cjs`).
   - Put the script in a directory where `require('playwright')` resolves; running it from a bare scratch dir fails with `ERR_MODULE_NOT_FOUND`.
   - For authenticated pages, fill the login form and submit first, wait ~2.5s, then navigate; wait for `document.fonts.ready` plus ~900ms before every screenshot.
   - Assert the page after every navigation: read `page.url()` and require a selector only that page has. A guarded route that bounces to `/login` still writes a screenshot, so an unchecked capture ships a login screen into the beat.
   - Shoot a viewport screenshot (`fullPage: false`) for any beat that shows the page as a 16:9 plane. A full-page image inside a 1080-tall plane is cropped by the plane and reads as a cut-off page; keep `fullPage: true` only for beats that scroll through the page.
   - Wait ~3.5s before shooting a modal that renders via html2canvas; it paints late.

3. Copy captures into the scaffold: `cp *.png app/public/textures/live/`, and repeat that copy after every later capture. `staticFile()` serves only the scaffold's own `public/`; a fresh capture left in the parent dir renders as a 404 and the beat comes out blank.

4. Settle the look before writing beat code: build one 1920×1080 HTML frame with the product's tokens plus a real screenshot, shoot it with Playwright, and get approval. A static frame costs seconds to change; a beat costs a full re-render.

5. Self-host display fonts rather than pulling a font package: fetch the Google CSS with a desktop UA, download the `woff2` files into `app/public/fonts/`, and write `src/fonts.css` with `@font-face` rules.
   In that CSS write `src:url('../public/fonts/x.woff2')` relative to the CSS file. A `/fonts/...` root path fails at bundle time with `<path> doesn't exist`.

6. Compose one component per beat with `Sequence`, and register the composition in `Root.tsx` with `fps` and `durationInFrames` you can compute from the brief. Keep palette and type from the product's own CSS tokens so the film inherits its look.

7. QA every beat as a still before encoding:
   `npx remotion still src/index.ts <CompId> out/qa/f<N>.png --frame=<N>` for each beat midpoint, then inspect each PNG.
   Fix composition errors here; a full render is minutes long and hides which beat is wrong.

8. Encode the film: `npx remotion render src/index.ts <CompId> out/promo.mp4 --crf=18`. Encoding needs no model: when the agent that composed the beats hits a usage limit after the stills pass, run this command yourself instead of restarting the job, since the composition and textures are already on disk.

9. Verify the deliverable with numbers before reporting: `ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate,codec_name -of default=noprint_wrappers=1 out/promo.mp4` and copy it to a directory the image/video tool can read.

10. When the file goes out through a chat, encode a second, smaller copy and send that one. A 30s 1080p CRF-18 master lands near 17MB, above WhatsApp's upload cap, and the send fails silently:
   `ffmpeg -y -loglevel error -i out/promo.mp4 -c:v libx264 -crf 27 -preset slow -pix_fmt yuv420p -c:a aac -b:a 96k out/promo-web.mp4`
   Keep the audio stream (`-c:a aac`, never `-an`) once the film has music; `-an` strips the soundtrack and the recipient gets a silent film with no error.
   Expect ~3MB at the same 1920x1080/30s; confirm with `ls -la` and `ffprobe` before attaching, and keep the CRF-18 master for the site.
   When the owner asks for no music, encode the chat copy with `-an` so it carries no audio track at all, and say in the report that there is no audio.
   A `message` call made while answering a subagent completion event refuses `media` and `attachments` ("Completion source replies cannot use the media argument"). Deliver the file through a one-shot automation instead: `openclaw cron add <name> "send <path> to <dest> with caption <text>" --at 2m --session current --channel <channel> --to <dest> --account <id> --announce --delete-after-run`, then confirm `delivered: true` in `openclaw cron runs <id>`. A job without `--to` fails closed as an ambiguous target.

## Audio

- Mount the bed once inside the root `AbsoluteFill`: `<Audio src={staticFile('audio/bgm.wav')} volume={0.22} />`. Keep it near 0.2 so captions stay readable.
- Ship no track of unknown licence. When the owner supplies nothing, synthesize a neutral pad one second longer than the film and call it a placeholder in the report:
  `ffmpeg -y -loglevel error -f lavfi -i "sine=frequency=110:duration=52" -f lavfi -i "sine=frequency=164.81:duration=52" -f lavfi -i "sine=frequency=220:duration=52" -filter_complex "[0:a]volume=0.30[a0];[1:a]volume=0.22[a1];[2:a]volume=0.14[a2];[a0][a1][a2]amix=inputs=3:normalize=0,tremolo=f=0.16:d=0.25,lowpass=f=900,aecho=0.8:0.7:120|260:0.30|0.18,afade=t=in:st=0:d=3,afade=t=out:st=47:d=5,volume=1.6" -ar 44100 app/public/audio/bgm.wav`
- Render silent first for rhythm approval, then add the bed; a wrong cut is cheaper to hear than to re-score.

## Owner taste (Arch Bay / Horizon)

These are his calls, learned over the Nov 2026 promo; apply them by default instead of asking again.

- Landscape 16:9, 1080p, 30fps. Length follows the content: ~30s for a single feature, 45–55s once it has a hook, a section per feature, and a roadmap.
- Warm paper look taken from the product tokens (cream ground, small radii, serif display + Songti body). Very light grain. No glow, no 3D flips, no bouncy easing. His words: 简约不简单.
- Structure he expects: theme title card naming the subject → the pain questions landing one at a time with 01/02/03 → “Welcome to <product>” → feature beats → section title → roadmap cards tagged “正在筹备” → closing Welcome.
- Wording: short and literal Chinese. He rejects anything the product does not actually do — “AI 自动填好” was pulled and replaced with “标准模板，三行填完”. Prefer concrete over clever: 待你探索 beats 带你探索.
- Never show a bare screenshot as a beat: every feature opens with a one-line intro card saying what it is, and the app chrome (LOCAL badge, logged-in username, dev banners) is cropped away.
- Order features by his priority and keep a feature next to its follow-up: MBTI, then tarot, then bazi together with its classics basis and the follow-up question beat. Do not interleave an unrelated feature between them.
- Privacy: no real chat content and no real personal readings (bazi birth data, MBTI results). Real marketplace listings are fine when he says so; otherwise seed demo sellers.
- Send a compressed copy for chat (≈3MB), keep the master, and report the spec line plus a numbered list of what changed.
- He iterates in short numbered notes and expects the next cut to change exactly those things and nothing else.

## Rules

- Remove an app header bar that slipped into a viewport screenshot by raising the plane's `scale` and giving `panY` a negative offset; `objectFit: cover` crops the wrong axis and still shows the bar.
- Give a beat's caption a light variant (`color:#fff` plus `textShadow`) when its page is dark or saturated; the default ink caption disappears against purple or black.
- Recompute the composition total after every beat reorder and re-render: a stale `durationInFrames` clips the tail and the outro never plays.
- Open with a theme title card that names the subject, then land the hook lines one at a time. Three stacked questions read as a single wall of text and lose their rhythm.
- Group related beats under a section title card, and keep a feature adjacent to its follow-up view; do not interleave an unrelated feature between a reading and the questions asked about it.
- Capture from the live product with real content when the owner approves it; keep private content (chats, names) out of frame entirely rather than blurring it.
- When a beat cannot be captured because its state needs a paid key or a generated reply, build it from the product's own tokens and say in the report that the beat is illustrative, not a screenshot.
- Inset the grain overlay rect (`x="-10%" y="-10%" width="120%" height="120%"`); a 100% turbulence rect leaves a visible light patch in a corner.
- Report the spec line the owner can check: resolution, fps, duration, size, and whether audio is present.
- When the owner says not to use their real data, seed demo content and capture as a demo account: register two fake users, put the seller role on one, and shoot the browse beat as the other. A marketplace grid usually hides the viewer's own listings, so one account leaves the grid empty.
- Shoot the marketplace beat only after the demo listings carry photos. Cards showing the empty-image placeholder read as a wireframe; supply or generate product shots before recording.
