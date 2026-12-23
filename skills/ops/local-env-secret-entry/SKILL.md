---
name: local-env-secret-entry
description: Use when the user will store an API key themselves or a tool is missing an env var: hidden-input Python upsert, stored-value length check, no echo.
---

# Local env-file secret entry

Use when an integration needs an API key the owner wants to enter personally, or the owner asks for a command to save a key.

## Steps

1. Find the env file the tool actually reads and list only key names, never values: `awk -F= '{print $1}' ~/.config/<tool>.env`. Keep the secret out of tracked files; confirm with `git check-ignore` if the file is inside a repo.
2. Check the file's line endings before writing: `tail -c 1 ~/.config/<tool>.env | od -c` shows whether the last line ends with `\n`. A single-line env file often lacks it, so a naive append lands on the same line as the existing key.
3. Send the owner one pasteable interactive Python block with the real file path and key name. Build the key name by concatenation so the message never contains `NAME=` with a value placeholder: the chat channel can replace that segment with `***`, and the owner then stores the literal `***`.

```zsh
python3 - <<'PY'
import getpass, os
n = "VAR" + "_NAME"
p = os.path.expanduser("~/.config/<tool>.env")
k = getpass.getpass(n + ": ").strip()
lines = [] if not os.path.exists(p) else [l if l.endswith("\n") else l + "\n" for l in open(p)]
lines = [l for l in lines if not l.startswith(n + "=")]
lines.append(n + "=" + k + "\n")
open(p, "w").writelines(lines)
os.chmod(p, 0o600)
print("saved", len(k))
PY
```

`getpass` reads the key without echoing; the list comprehension normalizes a missing trailing newline; the filter replaces an existing entry so reruns do not duplicate; `os.chmod` after the rewrite keeps the file private. Use the same concatenation in your own shell checks and Python probes, because the rewrite also hits tool-call text that contains the key name followed by `=` and a value.
4. Test the script on a temporary copy first with a dummy key and confirm the old keys survive and the new line is on its own line.
5. Give the owner a check command that never writes the key name next to `=`: the channel rewrites such a segment to `***`, and the owner's copy then fails with `grep: repetition-operator operand invalid`. Use variable interpolation or a `$1` comparison, and expect `1` for a well-formed 32-char lowercase-alnum key:

```zsh
n=VAR_NAME; grep -Ec "^${n}=[a-z0-9]{32}$" ~/.config/<tool>.env
awk -F= '$1=="VAR_NAME" {print "len=" length($2)}' ~/.config/<tool>.env
```

Do not send `cat`, `echo` of the file, or run with `set -x`. When the owner reports saved, check the file's mtime and read only the stored value's length (e.g. a Python snippet printing `len(value)`): a masked placeholder is 3 characters, and an invalid length means the command wrote `***` instead of the key — resend the Python block above instead of asking for the key in chat. If the file's mtime has not moved since your last check, the write never reached that file; tell the owner which path you inspected.
6. When one env file holds several keys and the owner says an API was updated, check and probe each key separately and report per key which is valid and which is still the placeholder; a valid sibling key does not prove the intended one was stored.
7. If another host (EC2, container) also needs the key, give a separate command for that host and do not move the value through chat.
8. After the length check passes, run the real call the key unlocks to prove it works: for an OpenAI-style LLM provider, GET `https://api.deepseek.com/models` with an `Authorization: Bearer <key>` header returns the model list; for FRED, GET `https://api.stlouisfed.org/fred/series/observations?series_id=DGS10&file_type=json&limit=1&api_key=<key>` returns observations or an `error_message`.

## Preferences

- Never ask the owner to paste a secret into chat; the owner prefers to enter keys themselves. A chat message with a key is a leak to rotate.
- Never send a command that contains `NAME=` next to a value placeholder; build the key name by concatenation as in step 3, because the channel can replace that segment with `***`.
