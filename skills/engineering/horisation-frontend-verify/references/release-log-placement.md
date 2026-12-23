# Release log placement

- Release notes and version history belong in System → App Version as a collapsed list at the top of `/admin/system`; do not put a release card on Home.
- When the owner reports the history missing:
  1. Confirm the live bundle carries the label: `curl -s https://horizonyhj.com/ | grep -o 'assets/index-[^"]*\.js'`, then fetch that file and `grep -c '历史版本'`.
  2. Open `/admin/system` and query `button[aria-controls="version-history"]`: read `aria-expanded` and check `document.getElementById('version-history')`.
  3. If the element exists but sits below other cards, move the version card to the top of the page instead of telling the user to scroll.
- Verify: default `aria-expanded=false`; one click expands and renders `#version-history`; the version card is the first card under the page heading; repeat at 390 and 1440.
