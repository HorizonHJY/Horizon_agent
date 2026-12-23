---
name: inspect-images
description: Verify a screenshot, image, or UI preview when the running model cannot see images. Use when read on an image returns "[model does not support images]" or a screenshot must be checked before reporting it.
---

# Inspecting an image when the model cannot see it

On this host the default model has no vision: `read` on a .png / .jpg returns
`[Current model does not support images]`, and the screenshot you just took is
otherwise invisible to you.

## Procedure

1. Get the tool: `const vi = (await catalog.search('view image inspect screenshot')).find(h => h.callableName === 'view_image')`. If the catalog has no `view_image` (the tool set varies by session), delegate the check to a session running a vision model: `sessions_spawn({agentId:"main", model:"anthropic/claude-opus-4-7", context:"isolated", mode:"run", task:"Call view_image on <absolute paths> and report <one specific fact per line>"})` — that child sees images and returns text. Use the script-assertion path below only when both fail.
2. Stage the file under `~/.openclaw/scratch/<name>/` first; view_image rejects paths under /tmp. Then call `vi({ path: <absolute path>, prompt: <what to confirm> })`. It runs a vision-capable model and returns a text description.
3. Ask for the specific facts you need (language, labels, layout, colours), not "describe this".
4. Confirm the result matches what you intended before attaching or reporting the screenshot.

## Verify in the script when you can

A vision description can mislabel an element (it once read an MBTI badge as a
'Role field'). When the screenshot script can log the exact state, prefer that:

1. Have the Playwright script `console.log` the assertions you care about — element counts (`p.locator('.x').count()`), `innerText`, `isVisible()`, a data attribute — and read them from the script's own output.
2. This is faster and more reliable than a vision model for exact state; use view_image for what a script cannot assert (overall layout, colour, 'does it look right').
3. Log the check even when you will also attach the screenshot, so the report can state what was actually verified.

## Rules

- Never retry `read` on an image; it fails identically every time.
- Check each screenshot before shipping it — the delivery standard is a preview the user can trust, so describe and confirm rather than attaching an unread image.
- If neither path can verify the image, report the preview as unverified instead of presenting it as evidence.
- When comparing two versions, build one composite image and state the layout in the prompt (top row A, left column old, right column new). A free-form request drifts between calls and mislabels the same defect on different files.
- Ask for a defect checklist with a position per item — leftover letters, floating specks, missing limb, eaten colour area — because an open-ended "does it look right" returns praise and misses them.
- Cross-check a claim the file can settle numerically: count alpha pixels or connected components with a short script when the vision answer says a part is missing or a speck is present.
- Crop and upscale the disputed region (3× on a contrasting background) before judging small detail such as a hand, a bezel or a hair edge. The same small model contradicts itself between calls when asked about that detail inside a full 400x560 frame, and agrees once the crop is the whole input.