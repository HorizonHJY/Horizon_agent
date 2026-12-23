# General Development Rules

These rules are cross-project and live only in Horizon_agent. Project docs should link here instead of copying them.

- **Do not build a second implementation.** Search existing components, libraries, style patterns (for example `*.xxx-*` CSS blocks), backend services and controllers first; reuse when it fits.
- **Prefer a reusable layer** (component, utility or service) over a page-specific one-off.
- **Delete superseded code.** Do not keep two implementations side by side.
- **Archive before deleting.** Move the old file to `_archive/`, keep it out of the build/package, and record the replacement and date in `_archive/README.md`.
- **Delivery notes** state what was reused, what was deleted, and what was archived.
