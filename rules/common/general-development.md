# General Development Rules

These rules are cross-project and live only in Horizon_agent. Project docs should link here instead of copying them.

- **Reuse first, one shared implementation.** See `constitution/coding.md` Rule 9. Search components, libraries, style patterns (for example `*.xxx-*` CSS blocks), backend services and controllers.
- **Delete superseded code.** Do not keep two implementations side by side. The one exception is an old copy outside the approved plan (`constitution/coding.md` Rule 9): leave it and list it as follow-up.
- **Archive before deleting.** Move the old file to `_archive/`, keep it out of the build/package, and record the replacement and date in `_archive/README.md`.
- **Delivery notes** state what was reused, what was deleted, and what was archived.
