#!/usr/bin/env python3
"""Regenerate the list in skills/INDEX.md from every skills/**/SKILL.md.

  python3 tools/skill-index.py          rewrite the list below the marker
  python3 tools/skill-index.py --check  exit 1 if INDEX.md is out of date

The table above the marker is written by hand; this script only checks that
every skill it names still exists. Reuses the dashboard's skill scan. Stdlib only.
"""
import re
import sys
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dashboard"))
from serve import load_skills  # noqa: E402

INDEX = ROOT / "skills" / "INDEX.md"
MARKER = "<!-- 以下由 tools/skill-index.py 生成，不要手改 -->\n"
MAX = 160


def summary(skill):
    """The description on one line, cut to MAX characters."""
    text = skill["description"]
    if text[:1] in ("", "|", ">"):  # block scalar or none: read the file
        source = Path(skill["abspath"]).read_text(encoding="utf-8")
        block = re.search(r"^description: *[|>][-+0-9]*[ \t]*\n((?:[ \t]+.*\n)+)", source, re.M)
        prose = re.search(r"^[A-Za-z].*$", source.split("\n---\n", 1)[-1], re.M)
        text = block.group(1) if block else prose.group(0) if prose else ""
    text = " ".join(text.split())
    if not text:
        sys.exit(f"{skill['ref']}: no description")
    return text if len(text) <= MAX else text[:MAX].rsplit(" ", 1)[0] + "…"


def render(skills):
    out = []
    skills = sorted(skills, key=lambda s: (s["category"], s["ref"]))
    for category, group in groupby(skills, key=lambda s: s["category"]):
        group = list(group)
        out.append(f"\n## {category} ({len(group)})\n\n")
        out += [f"- `{s['ref']}` — {summary(s)}\n" for s in group]
    return "".join(out)


def main():
    if sys.argv[1:] not in ([], ["--check"]):
        sys.exit(__doc__)
    skills = load_skills()
    current = INDEX.read_text(encoding="utf-8")
    head, marker, _ = current.partition(MARKER)
    if not marker:
        sys.exit(f"{INDEX}: marker line is missing")
    table = "\n".join(line for line in head.splitlines() if line.startswith("|"))
    unknown = set(re.findall(r"`([^`]+)`", table)) - {s["ref"] for s in skills}
    if unknown:
        sys.exit(f"INDEX.md names skills that do not exist: {', '.join(sorted(unknown))}")
    fresh = head + MARKER + render(skills)
    if sys.argv[1:]:
        if fresh != current:
            sys.exit("skills/INDEX.md is out of date: run python3 tools/skill-index.py")
    else:
        INDEX.write_bytes(fresh.encode("utf-8"))  # same newlines on Windows
    print(f"{len(skills)} skills, INDEX.md up to date")


if __name__ == "__main__":
    main()
