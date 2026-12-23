---
name: repo-secret-exposure-triage
description: Use when a repo may contain tracked credentials or a committed secret: scan files and history, remove and ignore, list exposed accounts, rotate, verify.
---

# Triage a committed secret

A secret in the current tree is only half the problem; git history keeps it readable. Remove the tracked file, identify the affected accounts, rotate them, and state whether history is still exposed.

1. List tracked credential-like files before guessing:

```bash
git ls-files | grep -Ei '(^|/)(\.env|.*secret.*|.*credential.*|.*password.*|users\.json.*|.*\.pem|.*\.key|.*\.db)$'
```

Inspect each hit. A migration dump or fixture can be tracked even when the live database is ignored.

2. Inspect the file without printing secret values. For JSON user dumps, list only usernames that have a non-empty password field:

```bash
git show HEAD:<path> | python3 -c '
import json,sys
obj=json.load(sys.stdin)
rows=obj if isinstance(obj,list) else (obj.get("users") if isinstance(obj.get("users"),list) else [{"username":k, **v} for k,v in obj.items() if isinstance(v,dict)])
print([r.get("username") for r in rows if r.get("password")])
'
```

3. Remove it from the current tree and prevent re-adding:

```bash
git rm --cached <path>
printf '\n<path>\n' >> .gitignore
git add .gitignore
git commit -m "security: remove tracked credential dump"
```

4. Check history and list the affected accounts:

```bash
git log --all --oneline -- <path>
git rev-list --all -- <path>
```

Every account named in the file must be treated as compromised and have its password rotated. Rotation is a user-visible action; report the usernames and ask before changing other people's accounts.

5. Decide on history. Removing the blob from all history requires a force-push and rewrites every clone. Do not do that without explicit approval. If history is not purged, say plainly that the secret remains readable in old commits, forks, and caches.

6. Verify the current tree and the ignore rule:

```bash
git ls-files <path>            # must print nothing
git check-ignore -v <path>     # must match the new .gitignore line
git status --short
```

Report what is true now: current tree clean, history still exposed or purged, and which accounts were rotated.

## Rules

- List usernames and counts only; secret values stay out of chat, logs, and test output.
- Claim "no plaintext secrets" only after both the current tree and history are addressed.
- Require explicit approval before force-pushing or rewriting history.
- A file ignored today may still be tracked from an earlier commit; use `git ls-files` as the test, not the ignore file alone.
