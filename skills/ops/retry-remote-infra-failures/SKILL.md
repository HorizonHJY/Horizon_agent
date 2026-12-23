---
name: retry-remote-infra-failures
description: Use when a deploy, push, or action download fails with a server-side error: classify infra vs change, retry once, verify the shipped artifact.
---

# Retry remote failures that are infrastructure, not the change

A red deploy or a rejected push means either the change is wrong or the remote had a bad
moment. Treating the second as the first spends an hour editing code that was already
correct, and leaves a needless "fix" commit behind.

## Classify from the failing step's own log

1. Read the step log, not the conclusion line.

```bash
gh run view <run-id> --log-failed 2>&1 | tail -40
gh run view <run-id> --json status,conclusion
```

2. Treat these as the remote, not the change:

- `curl: (22) ... returned error: 504` while an action downloads its own binary — the
  runner could not reach GitHub Releases, so the build never started.
- `remote: fatal error in commit_refs_rules` or
  `! [remote rejected] <ref> (fatal error in ...)` on `git push` — GitHub's rules service
  failed while evaluating the push.

3. Treat anything naming your files, compiler output, a test assertion, or a dependency
   version as the change, and debug it normally.

## Retry the same thing, not a modified thing

```bash
gh run rerun <run-id>        # same commit, failed jobs only
gh push origin main          # a rules-service rejection clears on its own
```

Do not amend, rebase, or add a fix commit for an infrastructure signature: it rewrites
history for a fault that was never yours, and the plain retry usually lands.

## Verify by what actually shipped

Resolve the run by commit, not by recency. Right after a push, `gh run list --limit 1` can still return the previous commit's run; its green conclusion says nothing about the new bundle. Read `databaseId` and `headSha` together and watch the row whose headSha matches `git rev-parse --short HEAD`.

```bash
gh run list --limit 3 --json databaseId,headSha -q '.[] | "\(.databaseId) \(.headSha[0:7])"'
```

```bash
gh run view <run-id> --json status,conclusion -q '"\(.status) \(.conclusion)"'
curl -s https://<host>/ | grep -o 'index-[A-Za-z0-9_-]*\.js' | head -1   # live asset
ls dist/assets | grep -o 'index-[A-Za-z0-9_-]*\.js' | head -1            # built asset
```

The two asset hashes must match. A `completed success` conclusion alone does not prove the
new bundle is being served; the hash comparison does.

Stop after one retry. If the same signature returns, report the remote fault with the run
id or the exact push error and wait; a third attempt changes nothing.
