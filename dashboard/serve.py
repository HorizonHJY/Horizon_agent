#!/usr/bin/env python3
"""Horizon_agent dashboard: a tiny stdlib-only HTTP server.

Routes
  /             -> dashboard/index.html
  /api/agents   -> JSON parsed from agents/*.md frontmatter + agents/REGISTRY.md
  /api/definitions[/<id>] -> whitelist index + safe metadata / redacted content
  /api/skills[/<id>]      -> skill catalog (categories, agent bindings, unbound)
                   and, for a non-installed skill, its redacted SKILL.md text
  /api/active   -> JSON of current OpenClaw activity (CLI probe, never fatal);
                   `runs` maps each session to a configured agent id with
                   state, started_at, task and a best-effort pipeline stage

Read-only against the repo. Binds 127.0.0.1 only. No third-party packages.
Python 3.9+.
"""
import argparse
import json
import ipaddress
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
AGENTS_DIR = os.path.join(REPO, "agents")
SKILLS_DIR = os.path.join(REPO, "skills")
SKILLS_MANIFEST = os.path.join(SKILLS_DIR, "installed.json")
REGISTRY = os.path.join(AGENTS_DIR, "REGISTRY.md")
INDEX = os.path.join(HERE, "index.html")
DEFINITIONS = os.path.join(HERE, "definitions.json")
OPENCLAW_CONFIG = "/Users/horizon/.openclaw/openclaw.json"

CLI_TIMEOUT_S = 20
ACTIVE_CACHE_S = 10
ACTIVE_WINDOW_MIN = 240  # how far back `openclaw sessions --active` looks


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


# --------------------------------------------------------------------------- #
# agents/*.md frontmatter
# --------------------------------------------------------------------------- #
FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)


def _parse_scalar(raw):
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] in "[{\"":
        try:
            return json.loads(raw)
        except ValueError:
            pass
    if raw[0] == "[" and raw[-1] == "]":
        return [p.strip().strip("'\"") for p in raw[1:-1].split(",") if p.strip()]
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "'\"":
        return raw[1:-1]
    return raw


def _list_field(value):
    """Frontmatter list field as a list of strings, from a JSON list or `a, b`."""
    if isinstance(value, str):
        return [v.strip() for v in value.split(",") if v.strip()]
    if isinstance(value, list):
        return [v.strip() for v in value if isinstance(v, str) and v.strip()]
    return []


def parse_frontmatter(text):
    """Minimal YAML subset: `key: value` lines, JSON/bracket lists, quoted strings."""
    m = FM_RE.match(text)
    if not m:
        return {}, text
    data = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        data[key.strip()] = _parse_scalar(val)
    return data, text[m.end():]


def load_personas():
    personas = []
    if not os.path.isdir(AGENTS_DIR):
        return personas
    for fn in sorted(os.listdir(AGENTS_DIR)):
        if not fn.endswith(".md") or fn == "REGISTRY.md":
            continue
        path = os.path.join(AGENTS_DIR, fn)
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except OSError as exc:
            personas.append({"file": "agents/" + fn, "error": str(exc)})
            continue
        fm, body = parse_frontmatter(text)
        tools = fm.get("tools", [])
        if isinstance(tools, str):
            tools = [t.strip() for t in tools.split(",") if t.strip()]
        headings = re.findall(r"^#{1,3}\s+(.+?)\s*$", body, re.M)
        personas.append({
            "file": "agents/" + fn,
            "name": fm.get("name") or fn[:-3],
            "description": fm.get("description", ""),
            "model": fm.get("model", ""),
            "tools": tools,
            "skills": _list_field(fm.get("skills", [])),
            "has_frontmatter": bool(fm),
            "body_lines": body.count("\n"),
            "headings": headings[:12],
            "mtime": datetime.fromtimestamp(os.path.getmtime(path)).astimezone().isoformat(timespec="seconds"),
        })
    return personas


# --------------------------------------------------------------------------- #
# agents/REGISTRY.md
# --------------------------------------------------------------------------- #
def _clean_cell(cell):
    cell = cell.strip()
    cell = re.sub(r"`([^`]*)`", r"\1", cell)
    return cell


def parse_md_tables(lines):
    """Return list of tables, each {header:[...], rows:[{col:val}]} from markdown lines."""
    tables, cur = [], None
    for line in lines:
        s = line.strip()
        if s.startswith("|"):
            cells = [_clean_cell(c) for c in s.strip("|").split("|")]
            if cur is None:
                cur = {"header": cells, "rows": []}
            elif all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c) and cells:
                continue  # separator row
            else:
                row = {}
                for i, h in enumerate(cur["header"]):
                    row[h] = cells[i] if i < len(cells) else ""
                cur["rows"].append(row)
        else:
            if cur is not None:
                tables.append(cur)
                cur = None
    if cur is not None:
        tables.append(cur)
    return tables


def split_sections(text):
    """Split on `## ` headings -> ordered list of (title, lines)."""
    sections, title, buf = [], "_preamble", []
    for line in text.splitlines():
        if line.startswith("## "):
            sections.append((title, buf))
            title, buf = line[3:].strip(), []
        else:
            buf.append(line)
    sections.append((title, buf))
    return sections


def _find_section(sections, needle):
    for title, lines in sections:
        if needle.lower() in title.lower():
            return title, lines
    return None, []


def _bullets(lines):
    out = []
    for line in lines:
        s = line.strip()
        if s.startswith("- "):
            out.append(_clean_cell(s[2:]))
    return out


# --------------------------------------------------------------------------- #
# skills/**/SKILL.md: catalog, installed manifest, agent bindings
# --------------------------------------------------------------------------- #
# A skill id is its directory path under skills/ with the separator replaced, so
# `design/data-visualization` -> `design__data-visualization`. Ids never contain
# a path separator, a dot or an escape, and a request id is only ever used as a
# dictionary key -- it is never joined to a filesystem path.
SKILL_ID_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9_-]*\Z")
_SKILL_SEGMENT_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9.-]*\Z")


def skill_id(relative_dir):
    """Id for a skill directory relative to skills/, or None if it is not safe."""
    segments = [s for s in relative_dir.replace(os.sep, "/").split("/") if s not in ("", ".")]
    if not segments or not all(_SKILL_SEGMENT_RE.match(s) for s in segments):
        return None
    candidate = "__".join(s.replace(".", "-") for s in segments)
    return candidate if SKILL_ID_RE.match(candidate) else None


def normalize_skill_ref(ref):
    """`skills/design/x/SKILL.md`, `design/x/` and `design/x` all mean the same skill."""
    ref = (ref or "").strip().strip("/")
    if ref.startswith("skills/"):
        ref = ref[len("skills/"):]
    if ref.endswith("/SKILL.md"):
        ref = ref[: -len("/SKILL.md")]
    return ref.strip("/")


def load_installed_manifest():
    """Explicit list of vendored third-party skills. Never inferred from size."""
    try:
        with open(SKILLS_MANIFEST, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return []
    entries = data.get("installed") if isinstance(data, dict) else data
    if not isinstance(entries, list):
        return []
    return [normalize_skill_ref(e) for e in entries if isinstance(e, str) and e.strip()]


def load_skills():
    """Scan ``skills/**/SKILL.md``; return summaries plus their absolute paths.

    The absolute path stays server-side: it is what the detail route opens, and
    it is deliberately absent from every JSON payload.
    """
    installed = set(load_installed_manifest())
    skills = []
    if not os.path.isdir(SKILLS_DIR):
        return skills
    for dirpath, _dirnames, filenames in os.walk(SKILLS_DIR):
        if "SKILL.md" not in filenames:
            continue
        path = os.path.join(dirpath, "SKILL.md")
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeError):
            continue
        fm, _body = parse_frontmatter(text)
        relative = os.path.relpath(dirpath, SKILLS_DIR).replace(os.sep, "/")
        if relative == ".":
            category = "general"
        elif "/" not in relative:
            category = "team"
        else:
            category = relative.split("/")[0]
        is_installed = relative in installed
        identifier = skill_id(relative)
        skills.append({
            "id": identifier,
            "ref": relative,
            "name": fm.get("name") or os.path.basename(dirpath),
            "category": category,
            "description": fm.get("description", ""),
            "installed": is_installed,
            # An installed skill is an upstream document: listed, never served.
            "has_detail": bool(identifier) and not is_installed,
            "abspath": path,
        })
    skills.sort(key=lambda item: (item["category"], item["name"].lower()))
    return skills


def skill_index():
    """id -> skill record, for lookups by a request-supplied id."""
    return {s["id"]: s for s in load_skills() if s["id"]}


def load_skill_bindings(personas=None, skills=None):
    """Resolve each persona's frontmatter `skills:` list against the scan.

    Returns (bindings, problems): bindings is one row per persona with resolved
    ids and unresolved raw entries; problems is a flat list of warnings.
    """
    personas = load_personas() if personas is None else personas
    skills = load_skills() if skills is None else skills
    by_ref = {s["ref"]: s for s in skills}
    bindings, problems = [], []
    for persona in personas:
        resolved, missing = [], []
        for raw in persona.get("skills", []):
            skill = by_ref.get(normalize_skill_ref(raw))
            if skill is None or not skill["id"]:
                missing.append(raw)
                problems.append("%s lists skill %r, which has no skills/<path>/SKILL.md"
                                % (persona.get("file", "?"), raw))
            elif skill["id"] not in resolved:
                resolved.append(skill["id"])
        bindings.append({"name": persona.get("name", ""), "file": persona.get("file", ""),
                         "skills": resolved, "missing": missing})
    for ref in load_installed_manifest():
        if ref not in by_ref:
            problems.append("skills/installed.json lists %r, which has no skills/<path>/SKILL.md" % ref)
    return bindings, problems


def validate_skill_bindings():
    """Every `skills:` entry and manifest entry resolves. Empty list == healthy."""
    return load_skill_bindings()[1]


def build_skills_payload():
    skills = load_skills()
    personas = load_personas()
    bindings, problems = load_skill_bindings(personas, skills)
    configured = {}
    try:
        for entry in load_registry().get("configured", []):
            if entry.get("persona") and entry.get("id"):
                configured.setdefault(entry["persona"], []).append(entry["id"])
    except Exception:
        configured = {}

    owners = {}
    for row in bindings:
        for identifier in row["skills"]:
            owners.setdefault(identifier, []).append(row["name"] or row["file"])

    categories = {}
    out_skills = []
    for skill in skills:
        bucket = categories.setdefault(skill["category"], {"id": skill["category"], "count": 0, "installed": 0})
        bucket["count"] += 1
        bucket["installed"] += 1 if skill["installed"] else 0
        out_skills.append({"id": skill["id"], "name": skill["name"], "category": skill["category"],
                           "description": skill["description"], "installed": skill["installed"],
                           "has_detail": skill["has_detail"],
                           "agents": owners.get(skill["id"], [])})
    agents = [dict(row, configured_as=configured.get(row["file"], [])) for row in bindings]
    agents.sort(key=lambda row: (not row["skills"], row["name"].lower()))
    return redact_data({
        "generated_at": now_iso(),
        "total": len(out_skills),
        "categories": sorted(categories.values(), key=lambda c: c["id"]),
        "skills": out_skills,
        "agents": agents,
        "unbound": [s["id"] for s in out_skills if s["id"] and not s["agents"]],
        "warnings": problems,
    })


def get_skill(requested_id):
    """Redacted SKILL.md for one non-installed skill. Id only, never a path."""
    if not isinstance(requested_id, str) or not SKILL_ID_RE.match(requested_id):
        return {"ok": False, "error": "not found"}, 404
    skill = skill_index().get(requested_id)
    if skill is None:
        return {"ok": False, "error": "not found"}, 404
    if skill["installed"]:
        return {"ok": False, "id": skill["id"],
                "error": "installed skill: intro only, detail is not served"}, 403
    try:
        with open(skill["abspath"], encoding="utf-8") as fh:
            content = fh.read()
    except (OSError, UnicodeError):
        return {"ok": False, "error": "skill unavailable"}, 503
    return redact_data({"ok": True, "id": skill["id"], "name": skill["name"],
                        "category": skill["category"], "format": "md",
                        "content": content}), 200


def load_registry():
    if not os.path.isfile(REGISTRY):
        return {"error": "agents/REGISTRY.md not found"}
    with open(REGISTRY, encoding="utf-8") as fh:
        text = fh.read()
    sections = split_sections(text)

    m = re.search(r"Last updated:\s*([0-9]{4}-[0-9]{2}-[0-9]{2})", text)
    last_updated = m.group(1) if m else ""

    def table_rows(needle):
        title, lines = _find_section(sections, needle)
        tables = parse_md_tables(lines)
        return title, (tables[0]["rows"] if tables else []), lines

    conf_title, configured_raw, _ = table_rows("configured agents")
    configured = []
    for r in configured_raw:
        configured.append({
            "id": r.get("Agent id", ""),
            "persona": r.get("Persona", "").replace("—", "").strip(),
            "model": r.get("Model (config)", r.get("Model", "")),
            "notes": r.get("Notes", ""),
        })

    pers_title, personas_raw, _ = table_rows("personas in this repo")
    reg_personas = []
    for r in personas_raw:
        reg_personas.append({
            "file": r.get("File", ""),
            "role": r.get("Role", ""),
            "tools": [t.strip() for t in r.get("Tools", "").split(",") if t.strip()],
            "default_model": r.get("Default model", ""),
            "use_when": r.get("Use when", ""),
        })

    route_title, routing_raw, route_lines = table_rows("model routing")
    routing = []
    for r in routing_raw:
        routing.append({
            "tier": r.get("Group", r.get("Tier", "")),  # §3 header became Group with the six-group workflow
            "model": r.get("Model", ""),
            "use": r.get("Use", ""),
        })
    routing_rules = _bullets(route_lines)

    pipe_title, pipe_lines = _find_section(sections, "working pipeline")
    pipeline_text = " ".join(l.strip() for l in pipe_lines if l.strip() and not l.startswith("#"))

    return {
        "file": "agents/REGISTRY.md",
        "last_updated": last_updated,
        "sections": [t for t, _ in sections if t != "_preamble"],
        "configured": configured,
        "configured_section": conf_title,
        "personas": reg_personas,
        "personas_section": pers_title,
        "routing": routing,
        "routing_rules": routing_rules,
        "routing_section": route_title,
        "pipeline_section": pipe_title,
        "pipeline_text": pipeline_text,
    }


def build_agents_payload():
    personas = load_personas()
    registry = load_registry()
    configured_files = {c["persona"] for c in registry.get("configured", []) if c.get("persona")}
    registry_files = {p["file"] for p in registry.get("personas", [])}
    for p in personas:
        p["configured_as"] = [c["id"] for c in registry.get("configured", []) if c.get("persona") == p["file"]]
        p["in_registry"] = p["file"] in registry_files
    return {
        "generated_at": now_iso(),
        "repo": REPO,
        "sources": ["agents/*.md (frontmatter)", "agents/REGISTRY.md"],
        "personas": personas,
        "registry": registry,
        "persona_only": [p["file"] for p in personas if p["file"] not in configured_files],
        "warnings": [
            "registry lists %s but no such file exists" % f
            for f in sorted(registry_files - {p["file"] for p in personas})
        ],
    }


# --------------------------------------------------------------------------- #
# /api/active  (CLI probe with fallbacks; never raises)
# --------------------------------------------------------------------------- #
_active_lock = threading.Lock()
_active_cache = {"ts": 0, "data": None}
# The CLI takes ~15s to reject an unknown subcommand, so remember a negative
# `subagents` probe for the life of the process instead of paying it per request.
_subagents_unsupported = {"flag": False, "note": ""}


def _run_json(cmd):
    """Run cmd, return (parsed_json | None, note)."""
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=CLI_TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, "%s: %s" % (" ".join(cmd), exc.__class__.__name__)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        return None, "%s exited %d: %s" % (" ".join(cmd), proc.returncode, err[0] if err else "")
    try:
        return json.loads(proc.stdout), "ok"
    except ValueError:
        return None, "%s returned non-JSON output" % " ".join(cmd)


def _normalize_session(s):
    age_ms = s.get("ageMs")
    updated = s.get("updatedAt")
    started = s.get("sessionStartedAt")
    return {
        "key": s.get("key", ""),
        "agentId": s.get("agentId", ""),
        "kind": s.get("kind", ""),
        "status": s.get("status") or "",
        "model": "/".join(x for x in [s.get("modelProvider"), s.get("model")] if x),
        "updatedAt": datetime.fromtimestamp(updated / 1000).astimezone().isoformat(timespec="seconds") if updated else "",
        "startedAt": datetime.fromtimestamp(started / 1000).astimezone().isoformat(timespec="seconds") if started else "",
        "ageMs": age_ms,
        "spawnedBy": s.get("spawnedBy") or s.get("parentSessionKey") or "",
        "label": s.get("label") or s.get("subagentLabel") or s.get("derivedTitle") or "",
        "totalTokens": s.get("totalTokens"),
        "aborted": bool(s.get("abortedLastRun")),
        "runtime": (s.get("agentRuntime") or {}).get("id", ""),
    }


# --------------------------------------------------------------------------- #
# session -> configured agent / state / pipeline stage (best effort, no guessing)
# --------------------------------------------------------------------------- #
RUNNING_WINDOW_MS = 10 * 60 * 1000          # any session with no status, updated this recently
SPAWN_RUNNING_WINDOW_MS = 60 * 60 * 1000    # a spawn child with no final status; the CLI does not tick updatedAt mid-run

# Mirrors the 8 stages in index.html / WORKFLOW.md. Index is 1-based.
STAGES = ["Intake", "Requirements", "Approval", "Plan", "Implement", "Review", "Deploy", "Daily CTO"]

# Ordered: first match wins. Matched against the session label only (the only
# free text the CLI gives us). "requirements review" must land on 2, "review the
# plan" on 6, so requirements/cto come before review and review before plan.
_STAGE_KEYWORDS = [
    (2, re.compile(r"requirement|需求", re.I)),
    (3, re.compile(r"approv|可以执行", re.I)),
    (8, re.compile(r"\bcto\b|daily review|日报|每日复盘", re.I)),
    (7, re.compile(r"deploy|merge|consolidat|rollout|部署|上线|合并", re.I)),
    (6, re.compile(r"review|audit|审查|审核|评审", re.I)),
    (4, re.compile(r"\bplan(ning|ner)?\b|计划|方案", re.I)),
    (1, re.compile(r"intake|restate|需求澄清", re.I)),
    (5, re.compile(r"implement|build|fix|refactor|migrat|实现|修复|开发|重构", re.I)),
]

# Agents whose configured role is a single pipeline stage. Anything not listed
# (main, fable-dev, architect) does several kinds of work, so no default.
_AGENT_STAGE = {
    "implementer": 5,
    "code-reviewer": 6,
    "database-reviewer": 6,
    "reviewer": 6,
}

_LABEL_PREFIX = re.compile(r"^\s*[A-Za-z][\w .-]{0,24}:\s+")  # "Fable: do x" -> "do x"


def _infer_stage(label, agent_id):
    for idx, rx in _STAGE_KEYWORDS:
        m = rx.search(label or "")
        if m:
            return idx, "label keyword %r" % m.group(0)
    if agent_id in _AGENT_STAGE:
        return _AGENT_STAGE[agent_id], "agent role (%s only does this stage)" % agent_id
    return None, "not inferable from label %r" % (label or "")


def _infer_state(sess):
    status = (sess.get("status") or "").lower()
    age = sess.get("ageMs")
    if sess.get("aborted"):
        return "aborted", "abortedLastRun"
    if re.search(r"running|active|streaming|busy", status):
        return "running", "status=%s" % status
    if re.search(r"done|idle|complete|finished|ended", status):
        return "done", "status=%s" % status
    if status in ("error", "failed", "failure"):
        return "error", "status=%s" % status
    if not status:
        # The CLI reports no status while a spawn child is mid-run and "done"
        # when it finishes; updatedAt is only written at turn boundaries, so a
        # child deep in a long tool loop looks untouched for many minutes.
        if age is not None and age < RUNNING_WINDOW_MS:
            return "running", "no status, updated %ds ago" % (age // 1000)
        if sess.get("kind") == "spawn-child" and age is not None and age < SPAWN_RUNNING_WINDOW_MS:
            return "running", "spawn child with no final status, last written %dm ago (CLI does not update mid-run)" % (age // 60000)
        return "unknown", "no status, last update %s" % (sess.get("updatedAt") or "?")
    return status, "status=%s" % status


def _match_agent(sess, configured_ids):
    aid = sess.get("agentId") or ""
    if aid in configured_ids:
        return aid, "agentId"
    key = sess.get("key") or ""
    for cid in sorted(configured_ids, key=len, reverse=True):
        if key.startswith("agent:%s:" % cid):
            return cid, "session key"
    label = (sess.get("label") or "").lower()
    for cid in sorted(configured_ids, key=len, reverse=True):
        if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(cid), label):
            return cid, "label"
    return None, "no configured agent id in agentId, key or label"


def build_runs(sessions, configured_ids):
    """Map normalized sessions to configured agents; returns (runs, unmapped)."""
    runs, unmapped = [], []
    for s in sessions:
        agent, how = _match_agent(s, configured_ids)
        if agent is None:
            unmapped.append({"key": s.get("key"), "agentId": s.get("agentId"), "label": s.get("label"), "why": how})
            continue
        state, state_basis = _infer_state(s)
        stage, stage_basis = _infer_stage(s.get("label") or "", agent)
        task = _LABEL_PREFIX.sub("", s.get("label") or "", count=1).strip() or s.get("label") or ""
        if not task and s.get("kind") == "direct":
            task = "direct chat"
        runs.append({
            "agent": agent,
            "matched_by": how,
            "key": s.get("key", ""),
            "kind": s.get("kind", ""),
            "label": s.get("label", ""),
            "task": task,
            "state": state,
            "state_basis": state_basis,
            "started_at": s.get("startedAt", ""),
            "updated_at": s.get("updatedAt", ""),
            "age_ms": s.get("ageMs"),
            "stage": stage,
            "stage_name": STAGES[stage - 1] if stage else None,
            "stage_basis": stage_basis,
            "model": s.get("model", ""),
            "parent": s.get("spawnedBy", ""),
            "tokens": s.get("totalTokens"),
        })
    order = {"running": 0, "unknown": 1, "error": 2, "aborted": 2, "done": 3}
    runs.sort(key=lambda r: (order.get(r["state"], 1), r["age_ms"] is None, r["age_ms"] or 0))
    return runs, unmapped


def _configured_ids():
    try:
        return [c["id"] for c in load_registry().get("configured", []) if c.get("id")]
    except Exception:
        return []


def probe_active():
    cli = shutil.which("openclaw")
    tried = []
    if not cli:
        return {"available": False, "fetched_at": now_iso(), "source": None, "tried": [], "runs": [], "unmapped": [],
                "note": "openclaw CLI not found on PATH; activity panel disabled. Roster still renders from the repo."}

    # 1) preferred: a subagents listing, if this CLI version has one
    if _subagents_unsupported["flag"]:
        data, note = None, "skipped (remembered): " + _subagents_unsupported["note"]
    else:
        data, note = _run_json([cli, "subagents", "list", "--json"])
        if data is None and ("does not know the command" in note or "unknown command" in note.lower()):
            _subagents_unsupported.update(flag=True, note=note)
    tried.append({"cmd": "openclaw subagents list --json", "result": note})
    if isinstance(data, (dict, list)):
        runs = data.get("runs") or data.get("subagents") or data if isinstance(data, dict) else data
        return {"available": True, "fetched_at": now_iso(), "source": "openclaw subagents list --json",
                "tried": tried, "window_minutes": None, "sessions": runs if isinstance(runs, list) else [],
                "runs": [], "unmapped": [], "raw_shape": "subagents",
                "note": "subagents CLI shape is not mapped to agents yet; office/workflow show everyone idle."}

    # 2) fallback: stored sessions across all agents, recent window
    cmd = [cli, "sessions", "--json", "--all-agents", "--active", str(ACTIVE_WINDOW_MIN), "--limit", "100"]
    data, note = _run_json(cmd)
    tried.append({"cmd": " ".join(["openclaw"] + cmd[1:]), "result": note})
    if isinstance(data, dict) and isinstance(data.get("sessions"), list):
        sessions = [_normalize_session(s) for s in data["sessions"]]
        sessions.sort(key=lambda s: (s["ageMs"] is None, s["ageMs"] or 0))
        configured_ids = _configured_ids()
        runs, unmapped = build_runs(sessions, configured_ids)
        return {"available": True, "fetched_at": now_iso(), "source": "openclaw sessions --json --all-agents",
                "tried": tried, "window_minutes": ACTIVE_WINDOW_MIN,
                "count": data.get("count"), "total_count": data.get("totalCount"),
                "stores": [st.get("agentId") for st in data.get("stores", []) if isinstance(st, dict)],
                "sessions": sessions, "raw_shape": "sessions",
                "configured_ids": configured_ids, "runs": runs, "unmapped": unmapped,
                "stages": STAGES, "running_window_ms": RUNNING_WINDOW_MS, "spawn_running_window_ms": SPAWN_RUNNING_WINDOW_MS}

    return {"available": False, "fetched_at": now_iso(), "source": None, "tried": tried, "runs": [], "unmapped": [],
            "note": "openclaw CLI present but neither `subagents list --json` nor `sessions --json` returned usable JSON."}


def get_active():
    with _active_lock:
        if _active_cache["data"] is not None and time.time() - _active_cache["ts"] < ACTIVE_CACHE_S:
            return dict(_active_cache["data"], cached=True)
        try:
            data = probe_active()
        except Exception as exc:  # belt and braces: never 500 the panel
            data = {"available": False, "fetched_at": now_iso(), "source": None, "tried": [], "runs": [], "unmapped": [],
                    "note": "unexpected error probing activity: %s" % exc}
        _active_cache.update(ts=time.time(), data=data)
        return dict(data, cached=False)



# --------------------------------------------------------------------------- #
# Read-only definitions: IDs from a local whitelist, never request-supplied paths
# --------------------------------------------------------------------------- #
MASK = "••••"
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)(\b(?:[\w-]+_(?:key|token|secret)|api[_-]?key|(?:access[_-]?)?token|secret|password|passwd)\b[\"']?\s*[:=]\s*)"
    r"(?:\"(?:\\.|[^\"\\\r\n])*\"|'(?:\\.|[^'\\\r\n])*'|[^\r\n,;\}\]]+)")
_AUTHORIZATION = re.compile(
    r"(?i)(\bauthorization\b[\"']?\s*[:=]\s*)"
    r"(?:\"(?:\\.|[^\"\\\r\n])*\"|'(?:\\.|[^'\\\r\n])*'|[^\r\n,;\}\]]+)")
_BEARER = re.compile(r"(?i)(\bbearer\s+)[^\s\"'`,;<>\}\]]+")
_TOKEN = re.compile(r"\b(?:(?:sk-|ghp_|github_pat_|xox[abp]-)[A-Za-z0-9_-]+|AKIA[0-9A-Z]{16}\b)")
_IP = re.compile(r"(?<![\w:])(?:[\da-fA-F]*:[\da-fA-F:.]+(?:%[\w.-]+)?|(?:\d{1,3}\.){3}\d{1,3})(?![\w])")


def redact(text):
    """Redact credentials and whole IP addresses before returning any source text."""
    text = _SECRET_ASSIGNMENT.sub(lambda m: m[1] + MASK, text)
    text = _AUTHORIZATION.sub(lambda m: m[1] + MASK, text)
    text = _BEARER.sub(lambda m: m[1] + MASK, text)
    text = _TOKEN.sub(MASK, text)

    def mask_ip(match):
        candidate = match[0]
        # A final period/colon can be prose punctuation or an IPv4 port delimiter.
        try:
            ipaddress.ip_address(candidate)
            return MASK
        except ValueError:
            for delimiter in (".", ":"):
                if delimiter in candidate:
                    address, suffix = candidate.rsplit(delimiter, 1)
                    try:
                        ipaddress.ip_address(address)
                        return MASK + delimiter + suffix
                    except ValueError:
                        pass
            return candidate

    return _IP.sub(mask_ip, text)


def redact_data(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {redact(str(k)): redact_data(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_data(v) for v in value]
    return value


def load_definitions():
    """Only this administrator-owned file grants access; no glob or web paths."""
    with open(DEFINITIONS, encoding="utf-8") as fh:
        groups = json.load(fh)
    return {entry["id"]: dict(entry, group=group)
            for group in ("agents", "projects") for entry in groups.get(group, [])}


def definition_path(entry):
    return os.path.join(REPO, entry["path"])


def get_definition(definition_id):
    entry = load_definitions().get(definition_id)
    if entry is None:
        return {"ok": False, "error": "not found"}, 404
    try:
        with open(definition_path(entry), encoding="utf-8") as fh:
            content = fh.read()
    except (OSError, UnicodeError):
        return {"ok": False, "error": "definition unavailable"}, 503
    return redact_data({"ok": True, "id": entry["id"], "title": entry["title"],
                        "format": os.path.splitext(entry["path"])[1][1:], "content": content}), 200


def _text(value):
    return value if isinstance(value, str) else None


def _texts(value):
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def load_definition_metadata():
    agents, servers = {}, []
    try:
        with open(OPENCLAW_CONFIG, encoding="utf-8") as fh:
            config = json.load(fh)
    except (OSError, ValueError):
        return agents, servers
    try:
        for name, entry in config.get("agents", {}).get("entries", {}).items():
            if not isinstance(entry, dict):
                continue
            model = entry.get("model")
            if isinstance(model, dict):
                model = model.get("primary")
            persona = re.search(r"Persona:\s*([^\s`]+)", _text(entry.get("description")) or "")
            tools = entry.get("tools", {})
            summary = None
            if isinstance(tools, dict):
                summary = {key: _texts(tools[key]) for key in ("allow", "deny") if key in tools}
                if isinstance(tools.get("profile"), str):
                    summary["profile"] = tools["profile"]
            subagents = entry.get("subagents", {})
            agents[name] = {"name": name, "model": _text(model),
                            "persona": persona[1] if persona else None,
                            "workspace": _text(entry.get("workspace")), "tools": summary,
                            "subagents": _texts(subagents.get("allowAgents"))
                            if name == "main" and isinstance(subagents, dict) else []}
    except (AttributeError, TypeError):
        agents = {}
    try:
        servers = list(config.get("mcp", {}).get("servers", {}).keys())
    except (AttributeError, TypeError):
        pass
    return agents, servers


def probe_automations():
    cli = shutil.which("openclaw")
    if not cli:
        return []
    data, _ = _run_json([cli, "automations", "list", "--json"])
    if isinstance(data, dict):
        data = data.get("automations", data.get("jobs", []))
    if not isinstance(data, list):
        return []
    out = []
    for entry in data:
        if not isinstance(entry, dict):
            continue
        # Do not copy nested objects from these free-form CLI fields.
        row = {key: entry.get(key) if isinstance(entry.get(key), (str, int, float, bool)) else None
               for key in ("name", "displayName", "nextRunAt", "lastRunAt", "lastRunStatus", "enabled", "agentId")}
        state = entry.get("state") if isinstance(entry.get("state"), dict) else {}
        for key in ("nextRunAt", "lastRunAt", "lastRunStatus"):
            if row[key] is None:
                value = entry.get(key + "Ms", state.get(key, state.get(key + "Ms")))
                row[key] = value if isinstance(value, (str, int, float, bool)) else None
        schedule = entry.get("schedule")
        row["schedule"] = {key: _text(schedule.get(key)) for key in ("kind", "expr", "tz")} if isinstance(schedule, dict) else None
        out.append(row)
    return out


def build_definitions_payload():
    definitions = []
    try:
        for entry in load_definitions().values():
            try:
                size = os.path.getsize(definition_path(entry))
            except OSError:
                size = None
            definitions.append({key: entry[key] for key in ("id", "title", "group")})
            definitions[-1].update(format=os.path.splitext(entry["path"])[1][1:], size=size)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    try:
        agents, servers = load_definition_metadata()
    except Exception:
        agents, servers = {}, []
    try:
        automations = probe_automations()
    except Exception:
        automations = []
    return redact_data({"definitions": definitions, "agents": agents,
                        "mcp_servers": servers, "automations": automations})


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    server_version = "hz-agent-dashboard/0.1"

    def _send(self, code, body, ctype):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False, indent=1), "application/json; charset=utf-8")

    def do_GET(self):
        path = urlparse(self.path).path
        try:
            if path in ("/", "/index.html"):
                with open(INDEX, "rb") as fh:
                    self._send(200, fh.read(), "text/html; charset=utf-8")
            elif path == "/api/agents":
                self._json(build_agents_payload())
            elif path == "/api/definitions":
                self._json(build_definitions_payload())
            elif path.startswith("/api/definitions/"):
                payload, code = get_definition(path[len("/api/definitions/"):])
                self._json(payload, code)
            elif path == "/api/skills":
                self._json(build_skills_payload())
            elif path.startswith("/api/skills/"):
                payload, code = get_skill(path[len("/api/skills/"):])
                self._json(payload, code)
            elif path == "/api/active":
                self._json(get_active())
            elif path == "/healthz":
                self._json({"ok": True, "time": now_iso()})
            else:
                self._json({"error": "not found", "path": path}, 404)
        except Exception as exc:
            self._json({"error": exc.__class__.__name__, "detail": str(exc)}, 500)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.log_date_time_string(), fmt % args))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8899)
    ap.add_argument("--host", default="127.0.0.1", help="bind address (default 127.0.0.1; keep it local)")
    ap.add_argument("--check", action="store_true", help="print /api/agents JSON and exit (no server)")
    args = ap.parse_args()
    if args.host != "127.0.0.1":
        ap.error("dashboard must bind to 127.0.0.1")
    if args.check:
        json.dump(build_agents_payload(), sys.stdout, ensure_ascii=False, indent=1)
        print()
        return
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print("hz-agent-dashboard serving %s on http://%s:%d/" % (REPO, args.host, args.port), file=sys.stderr)
    # warm the activity probe so the first page load does not wait on the CLI
    threading.Thread(target=get_active, name="active-warmup", daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
