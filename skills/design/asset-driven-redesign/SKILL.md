---
name: asset-driven-redesign
description: Use when the user hands a design brief plus an approved asset pack (characters, portraits) for a site redesign, or asks for a phased cinematic/scroll-driven build. Produces a working feature-branch preview without touching production, and a clear implemented-vs-needs-assets split.
---

# Redesigning a site from a brief and an asset pack

Turn a written brief plus approved image assets into a phased, working preview on a
feature branch. Never deploy to production without the user's approval.

## Steps

1. Read the brief in full and pull out: the objective, the supplied assets and their
   roles, the required interactions, the palette, and the phase list. Read any asset
   pack readme (CODEX_PROMPT.md or similar) before coding.
2. Audit the existing repo: stack, page structure, components, styles, public assets,
   and deploy config. Note the current palette tokens and layout, because the brief
   usually says "adapt to existing tokens".
3. Resolve the brief's open forks with the user before spawning an implementer. The
   answer changes the architecture, so do not guess: single-page scroll vs multi-page
   routes, whether an external template exists, whether assets go into git, and which
   phases to do now. Confirm the exact scope of the current phase.
4. Create a feature branch and copy the approved assets verbatim under a public
   assets path. Never regenerate, replace, recolor, warp faces, or add logos to
   approved character art; the user ships them as-is.
5. Animate static raster characters with transforms, crossfades, and coordinated
   state changes only. Do not stretch limbs or warp faces to fake motion. When the
   brief wants true articulated motion (walk cycle, separated book/hand layers),
   implement the closest static-pose version and list exactly which additional
   rigged assets or frames are still needed; request them separately.
6. Spawn the implementer (Codex) with the full repo facts and the resolved decisions
   in the prompt, not a pointer to re-read history. Require: run the build, capture
   screenshots at two viewports (desktop and 390 mobile), and report changed files,
   build output, and an explicit implemented-vs-needs-assets split. Instruct no
   commit, no push, no production deploy.
7. Verify the screenshots with view_image before showing them, then serve a live
   preview through the gateway portal and hand the user that URL (see
   references/serve-preview.md). Wait for approval before the next phase or any
   deploy.

## Rules

- Preserve SEO, semantic HTML, existing anchor ids, resume/contact links, and the
  deploy workflow; do not bake text into images and do not invent credentials.
- Keep the phased scope tight: implement only the current phase and leave clear
  interfaces for later phases, instead of building ahead and getting it reverted.
- Report honestly what was run: do not claim a preview or test that did not happen.
- Respect prefers-reduced-motion and keyboard/screen-reader access; animation must
  never be required to read the content.
- Work in a feature branch and treat production deploy as a separate, user-approved
  step.

## Check it worked

- The feature branch builds and screenshots show the intended palette and hero at two
  viewports with no horizontal overflow.
- The user has seen the preview and either approved or asked for changes.
- The report lists which effects are implemented and which still need additional
  rigged assets.
