# Re-theme a section onto the shared tokens

A section that carries its own palette reads as a different product. Move it onto the site tokens rather than hand-picking new colors.

1. Map its local variables first (`--t-velvet`, `--t-ink`, `--t-gilt` and friends) to the shared ones — background, surface, text, accent — so most rules change without being touched. Add a solid-accent variable for filled buttons that carry white text.
2. Grep the old literals to prove none survive: `grep -nE '#4a2c5e|#2a1836|c9a227|#f2e9dc' frontend/src/index.css` must return nothing. The same palette is often declared twice (main page and a history/modal variant); fix both blocks.
3. Re-check contrast for the new surface: light text on a dark ground becomes dark text on a light one, hover states must not turn into white-on-white, and deep black shadows drop to `rgba(26,26,26,.14~.28)` so they do not smear on cream.
4. Leave the artwork itself alone — retheme the frame, background, headings, buttons, hints and card backs, not the illustration.
5. Screenshot the page at 390, 834 and 1440 and confirm there is no white-on-white control and no leftover dark panel.
