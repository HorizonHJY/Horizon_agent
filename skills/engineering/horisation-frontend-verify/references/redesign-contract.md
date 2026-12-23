# Redesigning a page: read the backend contract first

The UI under-reports the backend. The Memo page showed only content/type/priority, but its list route already accepted `view` (today/tomorrow/week/planned/inbox/completed), `list_id`, `due_date` and a `memo_lists` table already existed — the whole Todoist-style redesign was a frontend-only change. Assuming the schema ends where the screen ends produces a worse design and a phantom migration.

1. Read the list route's accepted query params and the serializer, not the current JSX:
   - `grep -n "request.args.get" Backend/Controller/<area>_controller.py`
   - `grep -n "def _.*_to_dict" Backend/Controller/market_db.py`
   - print the dict keys. A field already returned costs nothing to show; a param the controller already filters on already has a working view.
2. Run `git status --short` and `git diff --stat` before proposing work. A backend file modified but not touched this session is uncommitted prior work the new frontend may already depend on; read its diff and ask whether to commit frontend and backend together instead of silently committing or dropping it.
3. When the endpoint accepts a richer filter than the screen exposes (calendar views, project/list grouping), do the UI grouping with those existing params instead of inventing a new grouping that needs a schema change.
