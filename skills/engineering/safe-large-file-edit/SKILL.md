---
name: safe-large-file-edit
description: Use when editing a large file (1000+ lines), when read returns truncated content, or to recover a file truncated by a read→write roundtrip. Targeted-edit method plus git recovery.
---

# Edit large files without truncating them

`read` truncates large files at a default line/byte cap and can return partial content. Writing a partial read back deletes the file's tail. Edit big files by targeted replacement, and recover any already-truncated file from git.

## Before editing, know the true size

```bash
wc -l path/to/file
git show HEAD:path/to/file | wc -l
```

If the file has far fewer lines than the committed version reports, a read was truncated — never write that content back.

## Prefer the native `edit` tool for targeted replacement

Use the `edit` tool with an `edits` array of `{oldText, newText}` objects. It replaces exact strings in place, never reads the whole file back, and returns `{changed, diff, patch, firstChangedLine}` so you see exactly what moved. `oldText` must match verbatim including indentation; when it does not match, `changed` is false and nothing is written, so a stale anchor fails safe instead of corrupting the file.

```js
const [edit] = await catalog.search("edit");
await edit({
  path: "/abs/path/file.jsx",
  edits: [{ oldText: "exact current text", newText: "replacement text" }],
});
```

Use `edit` whenever the target text contains `${}` or backticks — the python heredoc below breaks on those, but `edit` takes them as plain data.

## Fallback: exact-string replacement in a python heredoc

When `edit` is unavailable, run the shell exec (the tool that takes a `command` string), not the JavaScript code-mode exec. Use `assert` guards so a stale anchor fails loudly instead of silently corrupting the file:

```bash
cd <repo> && /opt/homebrew/bin/python3.11 - <<'PY'
import pathlib
p = pathlib.Path('frontend/src/pages/Market.jsx')
s = p.read_text()
old = "exact current text"
new = "replacement text"
assert old in s, "anchor missing"
s = s.replace(old, new, 1)
p.write_text(s)
print("ok")
PY
```

Repeat once per replacement. Use the quoted heredoc `<<'PY'` so `$` and backticks in the target text are not expanded by the shell. Keep each replacement small and exact — do not reconstruct the whole file.

## Change one line in package.json without reformatting it

Editing `package.json` with `JSON.parse` + `JSON.stringify` rewrites CRLF to LF and turns a one-line change into a whole-file diff. Replace the exact byte substring instead, then confirm `git diff --stat` shows 1 insertion and 1 deletion.

```bash
cd <repo> && /opt/homebrew/bin/python3.11 - <<'PY'
p = 'frontend/package.json'
b = open(p, 'rb').read()
old = b'"test": "old command"'
new = b'"test": "new command"'
assert old in b, 'line missing'
open(p, 'wb').write(b.replace(old, new, 1))
PY
git diff --stat
```

## Recover a file already truncated or corrupted

```bash
cd <repo> && git checkout HEAD -- path/to/file
wc -l path/to/file   # confirm it matches the committed count
```

Then re-apply the intended change with the heredoc method above.

## Verify before committing

```bash
cd <repo> && git diff --stat   # only the intended files, sensible +/- counts
```

Then build/test and push as normal.