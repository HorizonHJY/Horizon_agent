#!/usr/bin/env python3
"""Audit every installed skill against the Agent Skills spec.

Prints the total, each skill with issues, and the largest bodies.
Usage: python3 scripts/audit_skills.py
"""
import os
import re

ROOTS = [
    ('user-agents', os.path.expanduser('~/.agents/skills')),
    ('user-legacy', os.path.expanduser('~/skills')),
    ('plugin', os.path.expanduser('~/.openclaw/plugin-skills')),
    ('workshop', os.path.expanduser('~/.openclaw/agents/main/agent/workshop-skills')),
    ('custodian', '/opt/homebrew/lib/node_modules/openclaw/custodian-skills'),
    ('stock', '/opt/homebrew/lib/node_modules/openclaw/skills'),
]

NAME_RE = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')


def parse(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    fm = m.group(1) if m else ''
    body = text[m.end():] if m else text

    def field(key):
        hit = re.search(r'^' + key + r':\s*(.*)$', fm, re.M)
        if not hit:
            return None
        value = hit.group(1).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
            value = value[1:-1]
        return value

    return fm, body, field('name'), field('description')


def main():
    rows = []
    for label, root in ROOTS:
        if not os.path.isdir(root):
            continue
        for directory in sorted(os.listdir(root)):
            path = os.path.join(root, directory, 'SKILL.md')
            if not os.path.isfile(path):
                continue
            fm, body, name, desc = parse(path)
            issues = []
            if not fm:
                issues.append('no-frontmatter')
            if not name:
                issues.append('missing-name')
            else:
                if name != directory:
                    issues.append('name!=dir({})'.format(name))
                if not NAME_RE.match(name):
                    issues.append('bad-chars')
                if len(name) > 64:
                    issues.append('name>64')
            if not desc:
                issues.append('missing-desc')
            elif len(desc) > 1024:
                issues.append('desc>{}'.format(len(desc)))
            lines = body.count('\n') + 1
            if lines > 500:
                issues.append('body{}L'.format(lines))
            for ref in re.findall(r'\]\((?!https?:)([^)#]+)', body):
                if ref.startswith(('references/', 'scripts/', 'assets/')):
                    if not os.path.exists(os.path.join(root, directory, ref)):
                        issues.append('broken-ref({})'.format(ref))
            rows.append({'root': label, 'dir': directory, 'desc_len': len(desc or ''),
                         'lines': lines, 'issues': issues})

    print('total skills: {}'.format(len(rows)))
    bad = [r for r in rows if r['issues']]
    print('with issues: {}\n'.format(len(bad)))
    for r in bad:
        print('[{root}] {dir:34} lines={lines:4} desc={desc_len:4}  -> {issues}'.format(
            root=r['root'], dir=r['dir'], lines=r['lines'],
            desc_len=r['desc_len'], issues=', '.join(r['issues'])))

    print('\n--- largest bodies ---')
    for r in sorted(rows, key=lambda x: -x['lines'])[:8]:
        print('{:5}L  desc={:4}  [{}] {}'.format(r['lines'], r['desc_len'], r['root'], r['dir']))


if __name__ == '__main__':
    main()
