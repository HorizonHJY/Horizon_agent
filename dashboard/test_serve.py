#!/usr/bin/env python3
"""Unit checks for the /api/active mapping in serve.py (stdlib only).

Run:  python3 dashboard/test_serve.py
"""
import os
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
