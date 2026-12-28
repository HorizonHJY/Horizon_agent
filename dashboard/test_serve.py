#!/usr/bin/env python3
"""Unit checks for the /api/active mapping and read-only definitions in serve.py (stdlib only).

Run:  python3 dashboard/test_serve.py
"""
import os
import http.client
import json
import tempfile
import threading
from unittest.mock import patch
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serve  # noqa: E402

IDS = ["main", "architect", "reviewer", "implementer", "fable-dev", "code-reviewer", "database-reviewer"]


def sess(key, agent, label, status="", age=5000, kind="spawn-child", aborted=False):
    return {"key": key, "agentId": agent, "kind": kind, "status": status, "label": label,
            "ageMs": age, "updatedAt": "u", "startedAt": "s", "aborted": aborted}


class BuildRuns(unittest.TestCase):
    def runs(self, sessions):
        runs, unmapped = serve.build_runs(sessions, IDS)
        return {(r["agent"], r["task"]): r for r in runs}, unmapped

    def test_state_from_status_or_recency(self):
        got, _ = self.runs([
            sess("agent:code-reviewer:subagent:1", "code-reviewer", "", status="running"),
            sess("agent:fable-dev:subagent:2", "fable-dev", "Fable: thing", status="", age=30000),
            sess("agent:fable-dev:subagent:3", "fable-dev", "Fable: stale", status="", age=99999999),
            sess("agent:fable-dev:subagent:5", "fable-dev", "Fable: long run", status="", age=25 * 60 * 1000),
            sess("agent:main:other", "main", "", status="", age=25 * 60 * 1000, kind="direct"),
            sess("agent:fable-dev:subagent:4", "fable-dev", "Fable: old", status="", age=99999999, aborted=True),
            sess("agent:main:main", "main", "main chat", status="done", kind="direct"),
        ])
        self.assertEqual(got[("code-reviewer", "")]["state"], "running")
        self.assertEqual(got[("fable-dev", "thing")]["state"], "running")       # no status, updated < 10 min
        self.assertEqual(got[("fable-dev", "stale")]["state"], "unknown")       # no status, not recent
        self.assertEqual(got[("fable-dev", "long run")]["state"], "running")    # unfinished spawn child < 60 min
        self.assertEqual(got[("main", "direct chat")]["state"], "unknown")      # direct session, no status, > 10 min
        self.assertEqual(got[("fable-dev", "old")]["state"], "aborted")
        self.assertEqual(got[("main", "main chat")]["state"], "done")

    def test_stage_from_label_keywords(self):
        got, _ = self.runs([
            sess("k1", "fable-dev", "Fable: review daily trading brief plan"),   # review beats plan
            sess("k2", "implementer", "Requirements review for X"),              # requirements beats review
            sess("k3", "fable-dev", "Fable: plan the migration"),                # plan beats implement (migrat)
            sess("k4", "fable-dev", "Fable: deploy and merge"),
            sess("k5", "fable-dev", "Fable: cto daily"),
            sess("k6", "fable-dev", "Fable: dashboard office visualization"),    # nothing -> None
        ])
        self.assertEqual(got[("fable-dev", "review daily trading brief plan")]["stage"], 6)
        self.assertEqual(got[("implementer", "Requirements review for X")]["stage"], 2)
        self.assertEqual(got[("fable-dev", "plan the migration")]["stage"], 4)
        self.assertEqual(got[("fable-dev", "deploy and merge")]["stage"], 7)
        self.assertEqual(got[("fable-dev", "cto daily")]["stage"], 8)
        self.assertIsNone(got[("fable-dev", "dashboard office visualization")]["stage"])
        self.assertIn("not inferable", got[("fable-dev", "dashboard office visualization")]["stage_basis"])

    def test_stage_from_single_role_agents_only(self):
        got, _ = self.runs([
            sess("a", "code-reviewer", ""), sess("b", "implementer", ""),
            sess("c", "fable-dev", "Fable: x"), sess("d", "main", "", kind="direct"), sess("e", "architect", ""),
        ])
        self.assertEqual(got[("code-reviewer", "")]["stage"], 6)
        self.assertEqual(got[("implementer", "")]["stage"], 5)
        self.assertIsNone(got[("fable-dev", "x")]["stage"])
        self.assertIsNone(got[("main", "direct chat")]["stage"])
        self.assertIsNone(got[("architect", "")]["stage"])

    def test_agent_matching_by_id_key_label_or_unmapped(self):
        got, unmapped = self.runs([
            sess("agent:fable-dev:subagent:1", "fable-dev", "Fable: a"),
            sess("agent:code-reviewer:x", "", "b"),
            sess("agent:ghost:x", "ghost", "something for architect"),
            sess("agent:ghost:y", "ghost", "nothing"),
        ])
        self.assertEqual(got[("fable-dev", "a")]["matched_by"], "agentId")
        self.assertEqual(got[("code-reviewer", "b")]["matched_by"], "session key")
        self.assertEqual(got[("architect", "something for architect")]["matched_by"], "label")
        self.assertEqual([u["key"] for u in unmapped], ["agent:ghost:y"])

    def test_running_sorts_first_and_fields_present(self):
        runs, _ = serve.build_runs([
            sess("k1", "fable-dev", "Fable: done one", status="done", age=10),
            sess("k2", "fable-dev", "Fable: live one", status="", age=5000),
        ], IDS)
        self.assertEqual([r["task"] for r in runs], ["live one", "done one"])
        for f in ("agent", "label", "state", "state_basis", "started_at", "task", "stage", "stage_name", "stage_basis", "key"):
            self.assertIn(f, runs[0])

    def test_empty_is_valid(self):
        self.assertEqual(serve.build_runs([], IDS), ([], []))




class HttpCase(unittest.TestCase):
    """Shared loopback server fixture for the JSON routes."""

    @classmethod
    def setUpClass(cls):
        cls.server = serve.ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, path):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        conn.request("GET", path)
        response = conn.getresponse()
        status, body = response.status, json.loads(response.read())
        conn.close()
        return status, body


class Definitions(HttpCase):
    def test_whitelist_is_exactly_approved_files(self):
        entries = serve.load_definitions()
        # Grouped as in WORKFLOW.md: ① requirements, ② plan, ③ dev, ④ review, ⑤ QA, ⑥ release, cross-group.
        names = set(("requirements-analyst "
                     "planner architect database-reviewer frontend-designer "
                     "implementer tdd-guide build-error-resolver refactor-cleaner data-viz frontend-developer "
                     "code-reviewer python-reviewer security-reviewer frontend-reviewer taste-reviewer "
                     "e2e-runner "
                     "doc-updater "
                     "agent-reviewer cto memory-keeper meeting-secretary-agent registry").split())
        self.assertEqual({k for k, v in entries.items() if v['group'] == 'agents'}, names)
        self.assertEqual({v['path'] for v in entries.values() if v['group'] == 'agents'},
                         {'agents/' + ('REGISTRY' if n == 'registry' else n) + '.md' for n in names})
        self.assertEqual({v['path'] for v in entries.values() if v['group'] == 'projects'}, {
            '../Horisation/CLAUDE.md', '../Horisation/AGENTS.md', 'CLAUDE.md',
            '../StockTrading/CLAUDE.md', '/Users/horizon/AGENTS.md', '../horizon_profile/AGENTS.md'})
        self.assertEqual(len(entries), 29)

    def test_unlisted_ids_and_traversal_are_404(self):
        variants = ['unknown', '../agents/implementer.md', '%2e%2e/agents/implementer.md',
                    '%2E%2E%2fAGENTS.md', '/Users/horizon/AGENTS.md', 'agents/implementer.md',
                    'implementer/anything', 'implementer%2f..', '..%5cAGENTS.md',
                    'models.json', '.claude.json', '.env', 'openclaw.json',
                    'Horizon_MCP/README.md', 'Horizon_MCP/INSTALL.md',
                    '%2FUsers%2Fhorizon%2F.openclaw%2Fopenclaw.json']
        for variant in variants:
            with self.subTest(variant=variant):
                status, body = self.request('/api/definitions/' + variant)
                self.assertEqual(status, 404)
                self.assertNotIn('content', body)

    def test_fresh_file_content_and_unavailable_are_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'safe.md')
            whitelist = {'safe': {'id': 'safe', 'title': 'Safe', 'path': path, 'group': 'agents'}}
            with patch.object(serve, 'load_definitions', return_value=whitelist):
                with open(path, 'w') as f:
                    f.write('# First\nAPI_KEY=not-public\n')
                status, body = self.request('/api/definitions/safe')
                self.assertEqual(status, 200)
                self.assertEqual(set(body), {'ok', 'id', 'title', 'format', 'content'})
                self.assertEqual(body['content'], '# First\nAPI_KEY=••••\n')
                with open(path, 'w') as f:
                    f.write('# Changed')
                self.assertEqual(self.request('/api/definitions/safe')[1]['content'], '# Changed')
                os.unlink(path)
                status, body = self.request('/api/definitions/safe')
                self.assertEqual(status, 503)
                self.assertNotIn(directory, json.dumps(body))

    def test_redaction(self):
        cases = {
            'API_KEY=api-value': 'api-value',
            'export SERVICE_TOKEN=token-value': 'token-value',
            '"CLIENT_SECRET": "secret value"': 'secret value',
            'password: "space password"': 'space password',
            'password: plain secret phrase': 'secret phrase',
            'API_KEY="escaped\\\"secret-tail"': 'secret-tail',
            'Authorization: "Bearer escaped\\\"auth-tail"': 'auth-tail',
            "passwd='pass-value'": 'pass-value',
            'Authorization: Bearer auth-value': 'auth-value',
            '"Authorization": "Basic encoded-value"': 'encoded-value',
            'curl -H "Authorization: Bearer header-value"': 'header-value',
            'use Bearer bearer-value here': 'bearer-value',
            'sk-demo_123-xyz': 'sk-demo_123-xyz',
            'ghp_demo123': 'ghp_demo123',
            'http://192.168.1.24:8080/path': '192.168.1.24',
            'address 10.2.3.4.': '10.2.3.4',
            'host 2001:db8:85a3::8a2e:370:7334': '2001:db8:85a3::8a2e:370:7334',
            'http://[::1]:8899/': '::1',
            'mapped ::ffff:192.0.2.128': '::ffff:192.0.2.128',
            'link fe80::1%en0': 'fe80::1%en0',
            'unspecified ::': '::',
        }
        for text, secret in cases.items():
            with self.subTest(text=text):
                result = serve.redact(text)
                self.assertNotIn(secret, result)
                self.assertIn(serve.MASK, result)
        self.assertEqual(serve.redact('normal heading and model-v5.1'), 'normal heading and model-v5.1')

    def test_bare_and_camelcase_credential_assignments(self):
        names = ['api_key', 'apikey', 'api-key', 'apiKey', 'token', 'secret',
                 'access_token', 'access-token', 'accessToken', 'password', 'passwd',
                 'SERVICE_KEY', 'SERVICE_TOKEN', 'SERVICE_SECRET']
        for name in names:
            for assignment in (name + ': fixture-value', name.upper() + ' = fixture-value',
                               '"' + name + '": "fixture-value"'):
                with self.subTest(assignment=assignment):
                    result = serve.redact(assignment)
                    self.assertNotIn('fixture-value', result)
                    self.assertIn(serve.MASK, result)
        for text in ['notapikey: public', 'mytoken: public', 'secretary: public',
                     'myaccessToken: public']:
            with self.subTest(text=text):
                self.assertEqual(serve.redact(text), text)

    def test_additional_token_prefixes(self):
        tokens = [prefix + 'fixture123' for prefix in ['xoxa-', 'xoxb-', 'xoxp-', 'github_pat_']]
        tokens.append('AKIA' + '0123456789ABCDEF')
        for token in tokens:
            with self.subTest(prefix=token[:5]):
                self.assertEqual(serve.redact('credential ' + token + ' end'),
                                 'credential ' + serve.MASK + ' end')

    def test_metadata_projection_and_redaction(self):
        config = {
            'agents': {'entries': {
                'main': {'model': {'primary': 'model-one', 'token': 'hidden-model-token'},
                         'description': 'Do not expose prose. Persona: /repo/agents/implementer.md',
                         'workspace': '/workspace/192.168.1.24',
                         'tools': {'allow': ['read', {'token': 'hidden-tool-token'}], 'deny': ['exec'], 'env': {'API_KEY': 'hidden-env'}},
                         'subagents': {'allowAgents': ['implementer'], 'token': 'hidden-subagent-token'},
                         'apiKey': 'hidden-api-key'},
                'worker': {'model': 'sk-private-model', 'tools': {'profile': 'coding'}, 'description': 'private prose'},
            }},
            'mcp': {'servers': {'horizon': {'env': {'TOKEN': 'hidden-mcp-env'}, 'command': 'hidden-command'}}},
            'gateway': {'token': 'hidden-gateway-token'},
        }
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'config.json')
            with open(path, 'w') as f:
                json.dump(config, f)
            with patch.object(serve, 'OPENCLAW_CONFIG', path), patch.object(serve, 'probe_automations', return_value=[]):
                status, body = self.request('/api/definitions')
        self.assertEqual(status, 200)
        main = body['agents']['main']
        self.assertEqual(set(main), {'name', 'model', 'persona', 'workspace', 'tools', 'subagents'})
        self.assertEqual(main['model'], 'model-one')
        self.assertEqual(main['persona'], '/repo/agents/implementer.md')
        self.assertEqual(main['tools'], {'allow': ['read'], 'deny': ['exec']})
        self.assertEqual(main['subagents'], ['implementer'])
        self.assertEqual(body['mcp_servers'], ['horizon'])
        self.assertEqual(body['agents']['worker']['model'], serve.MASK)
        encoded = json.dumps(body)
        for secret in ['hidden-', 'private prose', 'Do not expose prose', '192.168.1.24']:
            self.assertNotIn(secret, encoded)
        self.assertEqual(set(body['definitions'][0]), {'id', 'title', 'group', 'format', 'size'})

    def test_automations_projection_drops_payload(self):
        source = {'automations': [{'name': 'daily', 'displayName': 'Daily', 'enabled': True,
                  'schedule': {'kind': 'cron', 'expr': '0 9 * * *', 'tz': 'America/Chicago', 'command': 'hidden-schedule'},
                  'nextRunAt': 123, 'lastRunAt': 122, 'lastRunStatus': 'ok', 'agentId': 'main',
                  'description': 'hidden-description', 'payload': {'text': 'hidden-payload'}, 'command': 'hidden-command'}]}
        with patch.object(serve.shutil, 'which', return_value='/bin/openclaw'), patch.object(serve, '_run_json', return_value=(source, 'ok')) as run:
            result = serve.probe_automations()
        run.assert_called_once_with(['/bin/openclaw', 'automations', 'list', '--json'])
        self.assertNotIn('hidden-', json.dumps(result))
        self.assertEqual(set(result[0]), {'name', 'displayName', 'schedule', 'nextRunAt', 'lastRunAt', 'lastRunStatus', 'enabled', 'agentId'})
        self.assertEqual(set(result[0]['schedule']), {'kind', 'expr', 'tz'})
        self.assertEqual(result[0]['nextRunAt'], 123)

    def test_automation_cli_timestamp_variants(self):
        rows = [{"name": "top-level", "nextRunAtMs": 123, "lastRunAtMs": 122},
                {"name": "state", "state": {"nextRunAtMs": 223, "lastRunAtMs": 222, "lastRunStatus": "error", "payload": "hidden"}}]
        with patch.object(serve.shutil, 'which', return_value='/bin/openclaw'), patch.object(serve, '_run_json', return_value=({"jobs": rows}, 'ok')):
            result = serve.probe_automations()
        self.assertEqual(result[0]['nextRunAt'], 123)
        self.assertEqual(result[0]['lastRunAt'], 122)
        self.assertEqual(result[1]['nextRunAt'], 223)
        self.assertEqual(result[1]['lastRunAt'], 222)
        self.assertEqual(result[1]['lastRunStatus'], 'error')
        self.assertNotIn('hidden', json.dumps(result))

    def test_sources_fail_independently(self):
        with patch.object(serve, 'OPENCLAW_CONFIG', '/does-not-exist'), patch.object(serve, 'probe_automations', side_effect=RuntimeError):
            body = serve.build_definitions_payload()
        self.assertEqual(len(body['definitions']), 29)
        self.assertEqual(body['agents'], {})
        self.assertEqual(body['mcp_servers'], [])
        self.assertEqual(body['automations'], [])
        with patch.object(serve.shutil, 'which', return_value=None):
            self.assertEqual(serve.probe_automations(), [])
        with patch.object(serve.shutil, 'which', return_value='/bin/openclaw'), patch.object(serve, '_run_json', return_value=(None, 'failed')):
            self.assertEqual(serve.probe_automations(), [])


def write_skill(root, relative, body="", description=""):
    directory = os.path.join(root, *relative.split("/"))
    os.makedirs(directory, exist_ok=True)
    with open(os.path.join(directory, "SKILL.md"), "w", encoding="utf-8") as fh:
        fh.write("---\nname: %s\ndescription: %s\n---\n%s" % (relative.split("/")[-1], description, body))


def write_persona(root, name, skills):
    with open(os.path.join(root, name + ".md"), "w", encoding="utf-8") as fh:
        fh.write('---\nname: %s\ndescription: d\ntools: ["Read"]\nskills: %s\n---\nbody\n'
                 % (name, json.dumps(skills)))


class SkillScan(unittest.TestCase):
    def fixture(self, directory, installed=None):
        """A skills/ tree with one nested, one top-level and one installed skill."""
        root = os.path.join(directory, "skills")
        write_skill(root, "design/demo", description="A demo skill")
        write_skill(root, "grill-requirements", description="Ask in rounds")
        write_skill(root, "design/vendored", body="x" * 50000, description="Huge upstream doc")
        manifest = os.path.join(root, "installed.json")
        with open(manifest, "w", encoding="utf-8") as fh:
            json.dump({"installed": installed if installed is not None else ["design/vendored"]}, fh)
        return root, manifest

    def test_scan_derives_ids_categories_and_keeps_paths_server_side(self):
        with tempfile.TemporaryDirectory() as directory:
            root, manifest = self.fixture(directory)
            with patch.object(serve, "SKILLS_DIR", root), patch.object(serve, "SKILLS_MANIFEST", manifest):
                got = {s["id"]: s for s in serve.load_skills()}
        self.assertEqual(set(got), {"design__demo", "design__vendored", "grill-requirements"})
        self.assertEqual(got["design__demo"]["category"], "design")
        self.assertEqual(got["design__demo"]["description"], "A demo skill")
        self.assertEqual(got["grill-requirements"]["category"], "team")
        self.assertTrue(got["design__demo"]["abspath"].endswith(os.path.join("design", "demo", "SKILL.md")))

    def test_installed_flag_comes_from_the_manifest_not_from_size(self):
        with tempfile.TemporaryDirectory() as directory:
            root, manifest = self.fixture(directory)
            with patch.object(serve, "SKILLS_DIR", root), patch.object(serve, "SKILLS_MANIFEST", manifest):
                marked = {s["id"]: s for s in serve.load_skills()}
                with open(manifest, "w", encoding="utf-8") as fh:
                    json.dump({"installed": ["skills/grill-requirements/SKILL.md"]}, fh)
                moved = {s["id"]: s for s in serve.load_skills()}
        # The 50 KB file is installed only while the manifest says so.
        self.assertEqual((marked["design__vendored"]["installed"], marked["design__vendored"]["has_detail"]), (True, False))
        self.assertEqual((marked["grill-requirements"]["installed"], marked["grill-requirements"]["has_detail"]), (False, True))
        # Manifest entries are normalised, so a mirror path form still matches.
        self.assertTrue(moved["grill-requirements"]["installed"])
        self.assertTrue(moved["design__vendored"]["has_detail"])

    def test_bindings_resolve_entry_forms_and_report_unknown_ones(self):
        with tempfile.TemporaryDirectory() as directory:
            root, manifest = self.fixture(directory, installed=["design/vendored", "design/gone"])
            agents = os.path.join(directory, "agents")
            os.makedirs(agents)
            write_persona(agents, "data-viz", ["skills/design/demo/SKILL.md"])
            write_persona(agents, "doc-updater", ["grill-requirements", "grill-requirements"])
            write_persona(agents, "planner", [])
            write_persona(agents, "ghost", ["design/not-here"])
            with patch.object(serve, "SKILLS_DIR", root), patch.object(serve, "SKILLS_MANIFEST", manifest), \
                    patch.object(serve, "AGENTS_DIR", agents):
                bindings, problems = serve.load_skill_bindings()
        rows = {row["name"]: row for row in bindings}
        self.assertEqual(rows["data-viz"]["skills"], ["design__demo"])
        self.assertEqual(rows["doc-updater"]["skills"], ["grill-requirements"])  # de-duplicated
        self.assertEqual(rows["planner"]["skills"], [])
        self.assertEqual(rows["ghost"]["missing"], ["design/not-here"])
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("design/not-here" in p for p in problems))
        self.assertTrue(any("installed.json" in p and "design/gone" in p for p in problems))

    def test_repo_bindings_and_manifest_all_exist(self):
        self.assertEqual(serve.validate_skill_bindings(), [])

    def test_payload_exposes_no_filesystem_paths(self):
        payload = serve.build_skills_payload()
        self.assertEqual(set(payload), {"generated_at", "total", "categories", "skills",
                                        "agents", "unbound", "warnings"})
        self.assertEqual(set(payload["skills"][0]),
                         {"id", "name", "category", "description", "installed", "has_detail", "agents"})
        self.assertEqual(set(payload["categories"][0]), {"id", "count", "installed"})
        self.assertEqual(set(payload["agents"][0]), {"name", "file", "skills", "missing", "configured_as"})
        encoded = json.dumps(payload)
        for leak in (serve.SKILLS_DIR, "abspath", '"ref"', "SKILL.md"):
            self.assertNotIn(leak, encoded)

    def test_known_repo_bindings_and_unbound_group(self):
        payload = serve.build_skills_payload()
        bound = {row["name"]: row["skills"] for row in payload["agents"] if row["skills"]}
        self.assertEqual(bound, {"requirements-analyst": ["grill-requirements"],
                                 "doc-updater": ["chain-check"],
                                 "data-viz": ["design__data-visualization"],
                                 "frontend-designer": ["design__hallmark", "design__ui-ux-pro-max",
                                                       "design__design-system", "design__design",
                                                       "design__prototype", "design__inspect-images"],
                                 "frontend-developer": ["engineering__horisation-frontend-verify",
                                                        "design__mobile-form-controls",
                                                        "design__modern-web-guidance",
                                                        "design__i18n-cn-en-spa", "design__inspect-images"]})
        owners = {s["id"]: s["agents"] for s in payload["skills"]}
        self.assertEqual(owners["design__data-visualization"], ["data-viz"])
        self.assertNotIn("chain-check", payload["unbound"])
        self.assertIn("verification-loop", payload["unbound"])


class SkillsApi(HttpCase):
    def test_index_route_matches_the_payload(self):
        status, body = self.request("/api/skills")
        self.assertEqual(status, 200)
        self.assertEqual(body["total"], len(body["skills"]))
        self.assertEqual(body["warnings"], [])

    def test_unknown_ids_paths_and_traversal_are_404(self):
        variants = ["unknown", "design/data-visualization", "..", "../agents/implementer.md",
                    "%2e%2e/skills/design/brand/SKILL.md", "skills%2Fchain-check",
                    "chain-check/SKILL.md", "chain-check%2f..", "..%5cAGENTS.md",
                    "installed.json", "grill-requirements.", "", "design__"]
        for variant in variants:
            with self.subTest(variant=variant):
                status, body = self.request("/api/skills/" + variant)
                self.assertEqual(status, 404)
                self.assertNotIn("content", body)

    def test_installed_skill_returns_intro_only(self):
        listed = {s["id"]: s for s in self.request("/api/skills")[1]["skills"]}
        self.assertTrue(listed["design__data-visualization"]["installed"])
        self.assertFalse(listed["design__data-visualization"]["has_detail"])
        status, body = self.request("/api/skills/design__data-visualization")
        self.assertEqual(status, 403)
        self.assertNotIn("content", body)
        self.assertFalse(body["ok"])

    def test_repo_skill_detail_is_served(self):
        status, body = self.request("/api/skills/chain-check")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), {"ok", "id", "name", "category", "format", "content"})
        self.assertEqual((body["name"], body["category"], body["format"]), ("chain-check", "team", "md"))
        self.assertIn("# Chain Check", body["content"])

    def test_detail_is_redacted_and_missing_file_is_503(self):
        with tempfile.TemporaryDirectory() as directory:
            root = os.path.join(directory, "skills")
            write_skill(root, "team-demo", body="API_KEY=not-public\nhost 10.2.3.4\n")
            manifest = os.path.join(root, "installed.json")
            with open(manifest, "w", encoding="utf-8") as fh:
                json.dump({"installed": []}, fh)
            with patch.object(serve, "SKILLS_DIR", root), patch.object(serve, "SKILLS_MANIFEST", manifest):
                status, body = self.request("/api/skills/team-demo")
                self.assertEqual(status, 200)
                self.assertNotIn("not-public", body["content"])
                self.assertNotIn("10.2.3.4", body["content"])
                self.assertIn(serve.MASK, body["content"])
                os.unlink(os.path.join(root, "team-demo", "SKILL.md"))
                status, body = self.request("/api/skills/team-demo")
        self.assertEqual(status, 404)  # the scan no longer lists it
        self.assertNotIn("content", body)

    def test_unreadable_approved_skill_is_503(self):
        skill = {"id": "x", "ref": "x", "name": "x", "category": "team", "description": "",
                 "installed": False, "has_detail": True, "abspath": "/does-not-exist/SKILL.md"}
        with patch.object(serve, "skill_index", return_value={"x": skill}):
            payload, code = serve.get_skill("x")
        self.assertEqual(code, 503)
        self.assertNotIn("content", payload)


if __name__ == "__main__":
    unittest.main(verbosity=2)
