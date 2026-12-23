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




class Definitions(unittest.TestCase):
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

    def test_whitelist_is_exactly_approved_files(self):
        entries = serve.load_definitions()
        # Grouped as in WORKFLOW.md: ① requirements, ② plan, ③ dev, ④ review, ⑤ QA, ⑥ release, cross-group.
        names = set(("requirements-analyst "
                     "planner architect database-reviewer "
                     "implementer tdd-guide build-error-resolver refactor-cleaner data-viz "
                     "code-reviewer python-reviewer security-reviewer frontend-reviewer taste-reviewer "
                     "e2e-runner "
                     "doc-updater "
                     "agent-reviewer cto meeting-secretary-agent registry").split())
        self.assertEqual({k for k, v in entries.items() if v['group'] == 'agents'}, names)
        self.assertEqual({v['path'] for v in entries.values() if v['group'] == 'agents'},
                         {'agents/' + ('REGISTRY' if n == 'registry' else n) + '.md' for n in names})
        self.assertEqual({v['path'] for v in entries.values() if v['group'] == 'projects'}, {
            '../Horisation/CLAUDE.md', '../Horisation/AGENTS.md', 'CLAUDE.md',
            '../StockTrading/CLAUDE.md', '/Users/horizon/AGENTS.md', '../horizon_profile/AGENTS.md'})
        self.assertEqual(len(entries), 26)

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
        self.assertEqual(len(body['definitions']), 26)
        self.assertEqual(body['agents'], {})
        self.assertEqual(body['mcp_servers'], [])
        self.assertEqual(body['automations'], [])
        with patch.object(serve.shutil, 'which', return_value=None):
            self.assertEqual(serve.probe_automations(), [])
        with patch.object(serve.shutil, 'which', return_value='/bin/openclaw'), patch.object(serve, '_run_json', return_value=(None, 'failed')):
            self.assertEqual(serve.probe_automations(), [])


class Skills(unittest.TestCase):
    def test_load_skills_reads_nested_frontmatter(self):
        with tempfile.TemporaryDirectory() as directory:
            root = os.path.join(directory, "skills")
            os.makedirs(os.path.join(root, "design", "demo"))
            with open(os.path.join(root, "design", "demo", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: demo\ndescription: A demo skill\n---\n")
            with patch.object(serve, "SKILLS_DIR", root):
                got = serve.load_skills()
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["name"], "demo")
        self.assertEqual(got[0]["category"], "design")
        self.assertEqual(got[0]["description"], "A demo skill")
        self.assertTrue(got[0]["path"].endswith("design/demo/SKILL.md"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
