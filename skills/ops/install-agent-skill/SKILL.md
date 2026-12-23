---
name: install-agent-skill
description: Use when asked to install a skill from a GitHub repo or a skills-add URL: installs it non-interactively, then reads and follows it.
---

# Install an AgentSkill from a repo

Skills published as GitHub repos install with the `skills` CLI. The install prompts interactively by default, so it aborts in a non-TTY shell.

1. Find the exact skill folder name, then install non-interactively with the agent selector and `-y`. A repo that publishes several skills installs a different one when `--skill` names a folder it does not have:

```bash
gh api repos/<owner>/<repo>/contents/skills --jq '.[] | .name'
npx --yes skills add <repo-url> --skill <skill-name> --agent '*' -y
```

When `skills/` is grouped by category (`skills/engineering/<name>/SKILL.md`), `contents/skills` returns the category folders, not skill names; list the leaf folders from the git tree instead and take the folder holding each `SKILL.md` as the skill name:

```bash
gh api "repos/<owner>/<repo>/git/trees/<branch>?recursive=1" \
  --jq '.tree[] | select(.path|endswith("SKILL.md")) | .path'
```

To install every skill in a multi-skill repo, omit `--skill` and keep `--agent '*' -y`; the CLI installs all of them. Afterwards compare the installed names against existing entries in `~/.agents/skills` for collisions and report how many landed.

Without `--agent '*'` and `-y` the CLI asks "Which agents do you want to install to?" and ends with "Interactive prompt required but stdin is not a TTY. Nothing was installed." A quoted `'*'` is required so the shell does not glob it.

2. Confirm it landed on disk:

```bash
ls -la ~/.agents/skills/<skill-name>/
```

Expect `SKILL.md` plus its `references/`, `templates/`, `scripts/` or `assets/` folders. The installer symlinks the folder into OpenClaw, so one install serves every agent. Run the installer from your home directory: when the current directory has no skill project, the CLI writes `./.agents/skills/` under that directory and `~/.agents/skills/` stays empty. If the files landed elsewhere, copy them in: `cp -R /path/to/.agents/skills/<skill-name> ~/.agents/skills/`.

3. Read the skill from disk to start work:

```bash
head -40 ~/.agents/skills/<skill-name>/SKILL.md
sed -n '30,120p' ~/.agents/skills/<skill-name>/SKILL.md
```

`skills_read` can answer "not available to this agent" right after install because the agent's skill index has not reloaded; read the on-disk `SKILL.md` instead of reporting the skill as missing.

4. Obey the skill's own entry gate before producing anything. Most skills branch on task mode and require a check or a user choice first; skipping the gate means building output the skill would have rejected.

5. Read any bundled script before running it. The installer warns that skills run with full agent permissions, and a repo skill is untrusted code until read.

## Required binaries

A skill whose frontmatter declares `metadata.openclaw.requires.bins` loads without its binary but fails on every run, so install the binary before reporting the skill ready. When the declared install kind is `uv`:

```bash
uv tool install <package>                 # brew install uv first if absent
ln -sf ~/.local/bin/<bin> /opt/homebrew/bin/<bin>
which <bin> && <bin> --doctor
```

`uv tool install` writes executables to `~/.local/bin`, which is not on PATH; symlink each one into `/opt/homebrew/bin` so later turns find it. Confirm with `which` and the tool's own `--doctor` output, not with the installer's success line.

## Claude Code plugin marketplaces

When the skill ships as a Claude Code plugin rather than a standalone AgentSkill repo, install it through Claude Code:

```bash
claude plugin marketplace add <owner>/<repo>
claude plugin install <plugin>@<marketplace>
claude plugin marketplace list
```

The installed copy is at `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/skills/<skill-name>/SKILL.md` (a multi-skill plugin has several `skills/` entries). Read `SKILL.md` from there and pass that absolute path to child sessions: `skills_read` does not see Claude Code plugins. Check the runtime the plugin names (Node version, browser) before reporting it ready.

## Skill inside a plugin bundle

When the skill lives in a multi-plugin repo such as `anthropics/knowledge-work-plugins`, the plugin has its own `.claude-plugin/plugin.json`, an optional `.mcp.json`, and a `<plugin>/skills/<name>/SKILL.md`. Installing the whole plugin can pull in unrequested MCP servers; when the user asked for one skill, copy just its skill file:

```bash
gh api repos/<owner>/<repo>/contents/<plugin>/skills/<name>/SKILL.md \
  --jq '.content' | base64 -d > ~/.agents/skills/<name>/SKILL.md
head -8 ~/.agents/skills/<name>/SKILL.md
```

Read the plugin's `.mcp.json` to list which external servers its examples expect, and tell the user when the skill is useful on its own without them.

## Repo-provided installer CLI

Some skill repos ship their own npm installer instead of a skills/ or .claude/skills layout. Install the CLI globally, check its own target list, then run the global init from your home directory:

```bash
npm install -g <package>        # then: which <cmd>
<cmd> init --help               # list accepted --ai / target names
<cmd> init --ai universal --global
ls -la ~/.agents/skills/<skill-folder>/
```

Use `--global` from `~`; without it the files land in the current project's `.agents/skills/`. When the CLI's `--ai` list has no OpenClaw value, use `universal` with `--global` — that is the choice whose installer output names `~/.agents/skills/`. The README's `--ai openclaw` spelling may not exist in the installed CLI version, so trust `init --help` and the installer's destination line, then confirm `SKILL.md`, `data/`, and `scripts/` on disk before reporting success.

## When the catalog has nothing

An empty ClawHub or official-catalog search does not mean the skill does not exist. Ask for the repo URL or package name, then install as above; the user naming a repo is sufficient authority to install it.
