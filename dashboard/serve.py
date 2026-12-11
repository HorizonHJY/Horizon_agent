#!/usr/bin/env python3
"""Horizon_agent dashboard: a tiny stdlib-only HTTP server.

Routes
  /             -> dashboard/index.html
  /api/agents   -> JSON parsed from agents/*.md frontmatter + agents/REGISTRY.md
  /api/active   -> JSON of current OpenClaw activity (CLI probe, never fatal)

Read-only against the repo. Binds 127.0.0.1 only. No third-party packages.
Python 3.9+.
"""
import argparse
import json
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
REGISTRY = os.path.join(AGENTS_DIR, "REGISTRY.md")
INDEX = os.path.join(HERE, "index.html")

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
            "tier": r.get("Tier", ""),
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
    return {
        "key": s.get("key", ""),
        "agentId": s.get("agentId", ""),
        "kind": s.get("kind", ""),
        "status": s.get("status", ""),
        "model": "/".join(x for x in [s.get("modelProvider"), s.get("model")] if x),
        "updatedAt": datetime.fromtimestamp(updated / 1000).astimezone().isoformat(timespec="seconds") if updated else "",
        "ageMs": age_ms,
        "spawnedBy": s.get("spawnedBy") or s.get("parentSessionKey") or "",
        "label": s.get("label") or s.get("subagentLabel") or s.get("derivedTitle") or "",
        "totalTokens": s.get("totalTokens"),
        "aborted": bool(s.get("abortedLastRun")),
        "runtime": (s.get("agentRuntime") or {}).get("id", ""),
    }


def probe_active():
    cli = shutil.which("openclaw")
    tried = []
    if not cli:
        return {"available": False, "fetched_at": now_iso(), "source": None, "tried": [],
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
                "raw_shape": "subagents"}

    # 2) fallback: stored sessions across all agents, recent window
    cmd = [cli, "sessions", "--json", "--all-agents", "--active", str(ACTIVE_WINDOW_MIN), "--limit", "100"]
    data, note = _run_json(cmd)
    tried.append({"cmd": " ".join(["openclaw"] + cmd[1:]), "result": note})
    if isinstance(data, dict) and isinstance(data.get("sessions"), list):
        sessions = [_normalize_session(s) for s in data["sessions"]]
        sessions.sort(key=lambda s: (s["ageMs"] is None, s["ageMs"] or 0))
        return {"available": True, "fetched_at": now_iso(), "source": "openclaw sessions --json --all-agents",
                "tried": tried, "window_minutes": ACTIVE_WINDOW_MIN,
                "count": data.get("count"), "total_count": data.get("totalCount"),
                "stores": [st.get("agentId") for st in data.get("stores", []) if isinstance(st, dict)],
                "sessions": sessions, "raw_shape": "sessions"}

    return {"available": False, "fetched_at": now_iso(), "source": None, "tried": tried,
            "note": "openclaw CLI present but neither `subagents list --json` nor `sessions --json` returned usable JSON."}


def get_active():
    with _active_lock:
        if _active_cache["data"] is not None and time.time() - _active_cache["ts"] < ACTIVE_CACHE_S:
            return dict(_active_cache["data"], cached=True)
        try:
            data = probe_active()
        except Exception as exc:  # belt and braces: never 500 the panel
            data = {"available": False, "fetched_at": now_iso(), "source": None, "tried": [],
                    "note": "unexpected error probing activity: %s" % exc}
        _active_cache.update(ts=time.time(), data=data)
        return dict(data, cached=False)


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
