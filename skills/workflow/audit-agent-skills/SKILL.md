---
name: audit-agent-skills
description: Use when asked to review installed skills, check Agent Skills spec compliance, or clean duplicate installs: audits frontmatter, folder names, body size and broken links.
---

# Audit installed skills

Run the checker before changing anything, fix only real violations, and move files rather than deleting them.

## 1. Get the spec, not a memory of it

The Anthropic repo only links onward now: `anthropics/skills` → `spec/agent-skills-spec.md` → `https://agentskills.io/specification`. Fetch that page and read it; the rules that fail audits are `name` 1-64 chars, lowercase `a-z0-9` plus single hyphens, no leading or trailing hyphen, **and it must equal the parent directory name**, `description` 1-1024 chars describing both what and when, body under ~500 lines.

## 2. Find every root, because shadowing hides duplicates

On this host the roots are:

```
~/.agents/skills                      # canonical for user-installed
~/skills                              # legacy; can shadow or be shadowed
~/.openclaw/plugin-skills             # ship with plugins
~/.openclaw/agents/main/agent/workshop-skills   # learned skills
/opt/homebrew/lib/node_modules/openclaw/skills  # stock; never edit, upgrades overwrite
/opt/homebrew/lib/node_modules/openclaw/custodian-skills
```

Run `scripts/audit_skills.py` (in this skill) to walk them all. It prints the total, every skill with issues, and the largest bodies, and also checks for broken `references/`, `scripts/`, `assets/` links.

A second pass is worth it for `description` fields with no trigger phrase (`Use when…`): they do not fail validation but the agent will not think to load the skill, which is the failure that matters.

Rewrite a triggerless description trigger-first and keep it under ~160 bytes: lead with `Use when asked to …`, then what the skill produces, and drop adjectives. `skill_workshop action=patch` prints an advisory when the result is longer, and every skill pays for its description in the startup metadata budget.

Edit learned skills through `skill_workshop`, never by writing the file directly: each patch keeps the previous version and can be restored, so a bad rewrite costs one command instead of the skill. Batch the patches one skill per call and pass a short reason.

## 3. Fix a name mismatch by renaming the folder

`name` must match the directory. Rename the directory to the declared `name` (`mv skills/old-prefix-name skills/name`) rather than editing the frontmatter, so a vendor prefix does not leak into the skill id.

After a rename, `skills_search` may still report the old path from its index. Trust `ls` and re-run the script instead of concluding the rename failed.

## 4. Dedupe only after diffing

Two copies of one skill are common (`~/.agents/skills` and `~/skills`). The runtime reads one of them, so edits to the other silently do nothing.

```bash
for s in $(comm -12 <(ls ~/.agents/skills|sort) <(ls ~/skills|sort)); do
  diff -rq "$HOME/.agents/skills/$s" "$HOME/skills/$s" >/dev/null 2>&1 && echo "IDENTICAL $s" || echo "DIFFERENT $s"
done
```

Identical copies are safe to drop. When they differ, the difference is usually the `description`: the richer copy carries the `Use when…` triggers. Keep the richer copy (normally `~/.agents/skills`) and inspect the diff before moving anything.

Move the redundant copy into a dated backup dir, never `rm`:

```bash
BK="$HOME/.openclaw/skill-backups/$(date +%F)"; mkdir -p "$BK"
mv "$HOME/skills/<name>" "$BK/<name>"
```

## 5. Report numbers, not adjectives

State: total skills scanned, violations before and after, which folders were moved and where they went, and any remaining known gaps. Re-run the script and quote `with issues: 0` as the proof.

Never edit anything under `node_modules`; a package upgrade replaces it and the fix disappears.
