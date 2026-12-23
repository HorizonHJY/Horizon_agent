---
name: background-removal
description: Use when asked to cut a subject out of a photo or sheet into a transparent PNG. Handles light-on-white art and printed text.
---

# Background removal with rembg

rembg (U2-Net segmentation) cuts a subject out reliably. Two defaults fail on this host and each costs a round trip:

- `pip install rembg` alone leaves the onnxruntime backend out; `remove()` then errors "No onnxruntime backend found". Install `pip install "rembg[cpu]"`.
- The default model `u2net` is 176 MB and its download stalled here (the call sat idle, printing nothing). Use the lightweight `u2netp` (4.6 MB) via `new_session('u2netp')` — fine for portraits, downloads in seconds.

## Procedure

1. Choose the mask method from the background, not from habit. A busy or photographic background takes rembg; a flat page colour (white poster, one pastel band per row) takes the ink mask here or the hybrid in step 5. rembg drops white clothing and thin hands against a white page even when the outline is perfect. For one uniform page colour take `ink = np.linalg.norm(a.astype(np.int16) - 255, axis=-1) > 32` and fill only small enclosed pockets: it needs no model and cannot lose near-white clothing. A threshold near 12 pulls JPEG ringing into the mask and leaves pale blotches on the figure.
2. Blank printed text in the source before plain segmentation. Measure the caption bands from an ink profile and paint them to the page colour:

```python
ink = np.linalg.norm(a.astype(np.int16) - 255, axis=-1) > 40
prof = ink.mean(axis=1)   # per-row ink density, read it in 10 px steps
```

A density drop to about 0.1 followed by a rise marks a text band. Blank the title/caption ink and the type-label ink too: sample the label colour (for example rgb(123,60,69)) and clear only blobs whose bbox is 60 px or less. Labels printed beside the figure touch the body, so no segmenter removes them later.
3. Segment the whole sheet in one pass on a 2× LANCZOS upscale, never one cell at a time: repeating watermark and caption text reads as background texture when the model sees the full sheet. `new_session('isnet-general-use')` keeps light art better than `u2netp`.
4. Keep every mask component that intersects a dilated body mask, not only the largest, and dilate that body mask generously — 45 px on a 2× upscale. A hand or prop a few pixels off the body is a separate component and vanishes under a largest-component rule. After padding, drop leftover specks on the final canvas by connected-component area: remove anything under `max(400, 0.003 * largest_component)`. When you recover missing parts pixel by pixel instead of by component, admit only pixels clearly darker than the page (`> 45`): halo pixels admitted at the page threshold form a pale fringe around the figure.
5. Hybrid mask for a flat white page:

```python
def fill_small_holes(mask, max_area=2500):
    inv = ~mask
    lab, n = ndimage.label(inv, structure=np.ones((3, 3), dtype=bool))
    border = set(lab[0, :]) | set(lab[-1, :]) | set(lab[:, 0]) | set(lab[:, -1])
    out = mask.copy()
    for i in range(1, n + 1):
        if i in border:
            continue
        m = lab == i
        if int(m.sum()) <= max_area:
            out |= m
    return out

white = np.linalg.norm(a.astype(np.int16) - 255, axis=-1) <= 16
fg = ~flood_from_border(white)          # invert the page flood
mask = isnet_mask | (fg & ndimage.binary_dilation(isnet_mask, iterations=8))
mask = fill_small_holes(mask)
```

The flood term restores light clothing that lies outside the outline, and clamping it to a dilated ISNet mask stops it leaking through an open outline such as a white blouse. Fill holes with `fill_small_holes`, never `ndimage.binary_fill_holes`: a blanket fill turns the real background pockets a pose creates — armpit, under the chin, between the legs — into opaque pale patches.
6. Reuse one session across all images:

```python
from rembg import remove, new_session
from PIL import Image

session = new_session('isnet-general-use')  # 'u2netp' for a plain portrait on a contrasting background
out = remove(Image.open(src), session=session, alpha_matting=True,
             alpha_matting_foreground_threshold=240,
             alpha_matting_background_threshold=10,
             alpha_matting_erode_size=8)
out.save(dst)  # RGBA PNG, transparent
```

7. Build RGBA from the source pixels: alpha is a Gaussian filter (sigma 0.8) of the mask, then unmix the edge colour against the sampled page colour with F = (C - (1 - alpha) * B) / alpha. Subtracting a blanket white instead crushes the art's own dark outline into a grey rim.
8. Normalise every output: trim to the alpha bbox, scale to fit, pad to one canvas size with an equal margin (400x560 with 0.06 padding for a 4x4 character sheet), then save as RGBA PNG and point the app at `.png`.
9. Verify before reporting. Mirror outputs to `~/.openclaw/scratch/<name>/` because view_image cannot read /tmp, composite each on a dark (#1a1a1a) and a white background, and ask for a defect list — leftover letters, floating specks, missing limb, eaten clothing — instead of a description. Also count alpha pixels per output: a version that loses thousands of pixels lost a body part. Measure completeness from the mask, not from a description: `miss = ink[y0:y1, x0:x1] & ~mask[y0:y1, x0:x1]` inside the figure's own bbox, and report the percentage plus the biggest missed blob. A hand is hundreds of pixels; 0.5-3% spread over blobs under about 200 px is edge anti-aliasing. Judge hands, feet and props on a 3× crop of that region on a dark background: a full-frame description of a 400x560 cutout contradicts itself between calls on limb detail, while the crop does not. Judge pale blotches the same way on the crop, because a count of near-white opaque pixels mixes real white clothing with artefacts. Re-run both numbers after every pipeline change before reporting: a fix that restored missing hands also refilled background pockets into pale patches, and only the second count showed it. To pick between two runs, paste them side by side (old left, new right) with the row/column meaning stated in the prompt and ask which side is more complete; that answers more reliably than asking about each run alone.
10. Confirm cell labels against the sheet you actually cut. Read the character in each finished PNG and check it against the filename; a poster can order its rows differently from the previous one, and a swapped row mislabels eight files while every image still looks correct. `view_image` on the contact sheet plus one line per cell is enough.

## Rules

- The first `remove()` downloads the model silently — no output while fetching. A call that sits idle with no output is downloading, not hung: `u2netp` finishes in seconds, the default `u2net` may stall indefinitely.
- `alpha_matting=True` tightens the edge, but a thin light outline that remains is the source art's own outline, not a removal artifact — it cannot be removed without losing the character.
- Lettering printed on a prop inside the figure (a brand on a bag, a watermark across the art) is design, not leftover text. Name it in the report and leave it unless the user asks.
- Never merge finished PNGs from two runs to combine their strengths: each run scales and pads independently, so the union is misaligned. Rebuild both masks in source space and union those.
