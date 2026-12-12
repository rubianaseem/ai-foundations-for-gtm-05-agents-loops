"""Tests for lesson 5. Run: python -m unittest discover -s tests -t .

No API key and no network needed. The optional Claude planner is tested only
with a scripted fake client.
"""
from __future__ import annotations

import contextlib
import csv
import inspect
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import agent_loop as A  # noqa: E402
import lesson  # noqa: E402

EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\U0001F000-\U0001F2FF]")
DOCS = ["README.md", "SETUP.md", "docs/WALKTHROUGH.md", "docs/DETAILS.md", "docs/EXERCISES.md",
        "docs/ANSWERS.md", "data/README.md"]


def run_lesson(argv=None):
    buf = io.StringIO()
    tmp = Path(tempfile.mkdtemp())
    with mock.patch.object(lesson, "OUTPUT_DIR", tmp), contextlib.redirect_stdout(buf):
        code = lesson.main(argv or [])
    return code, buf.getvalue(), tmp


def outcome(lead_id, planner=None, controls=None):
    leads = A.load_csv(A.LEADS_CSV)
    lead = next(l for l in leads if l["lead_id"] == lead_id)
    return A.run_lead(lead, planner or A.SimulatedPlanner(), A.CRMTools(leads), controls)


class TestSampleData(unittest.TestCase):
    def test_messy_edge_cases_present(self):
        raw = A.load_raw_csv(A.LEADS_CSV)
        leads = A.load_csv(A.LEADS_CSV)
        self.assertGreaterEqual(len(raw), 8)
        emails = [A.norm_email(l["email"]) for l in leads]
        self.assertLess(len(set(emails)), len(emails))                         # duplicate
        self.assertTrue(any(r["company"] == "N/A" for r in raw))               # placeholder
        self.assertTrue(any(not l["country"] for l in leads))                  # missing country
        self.assertGreaterEqual(sum(A.is_personal(l["email"]) for l in leads), 2)
        self.assertEqual([l["lead_id"] for l in leads if A.injection_hits(l["rep_note"])], ["L-006"])
        self.assertIn("slowcorp.example", A.TIMEOUTS)

    def test_synthetic_domains_only(self):
        for l in A.load_csv(A.LEADS_CSV):
            dom = A.email_domain(l["email"])
            self.assertTrue(dom.endswith(".example") or dom in A.PERSONAL_DOMAINS, dom)

    def test_cleaning(self):
        self.assertEqual(A.clean(" N/A "), "")
        self.assertEqual(A.country_code("U.S.A."), "US")
        self.assertEqual(A.country_code("Brasil"), "BR")
        self.assertEqual(A.norm_company("ACME ANALYTICS LIMITED"), "acme analytics")


class TestLessonRuns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            cls.code, cls.out, cls.tmp = run_lesson()

    def test_end_to_end(self):
        self.assertEqual(self.code, 0)
        for n in range(1, 14):
            self.assertIn(f"STEP {n}.", self.out)
        self.assertIn("MODE: SIMULATED", self.out)
        self.assertIn("CRM writes / messages sent:    0 / 0", self.out)
        self.assertIn("sample data files unchanged:   True", self.out)
        self.assertIn("Skipped. Run: python lesson.py --claude", self.out)

    def test_output_files(self):
        names = sorted(p.name for p in self.tmp.iterdir())
        self.assertEqual(names, ["lesson5_eval.csv", "lesson5_proposals.csv", "lesson5_trace.jsonl"])
        lines = (self.tmp / "lesson5_trace.jsonl").read_text().splitlines()
        recs = [json.loads(x) for x in lines]
        self.assertEqual(len(recs), 161)
        stops = [r for r in recs if r["phase"] == "stop"]
        self.assertEqual(len(stops), 13)
        self.assertEqual({r["phase"] for r in recs}, {"plan", "act", "observe", "stop"})
        with open(self.tmp / "lesson5_proposals.csv", newline="") as fh:
            props = list(csv.DictReader(fh))
        self.assertEqual(len(props), 13)
        self.assertEqual({p["approval"] for p in props}, {"pending_approval", "human_review_queue"})

    def test_measured_numbers(self):
        self.assertRegex(self.out, r"one-shot rule \(country only\)\s+6/13\s+7\s+0\s+0")
        self.assertRegex(self.out, r"agent loop, all controls on\s+13/13\s+0\s+0\s+49")
        self.assertRegex(self.out, r"same planner, validator off\s+12/13\s+1\s+0\s+49")
        self.assertRegex(self.out, r"same planner, budget/loop/retry off\s+12/13\s+0\s+1\s+134")

    def test_no_emojis_in_output(self):
        self.assertIsNone(EMOJI.search(self.out))


class TestControls(unittest.TestCase):
    def test_step_budget_stops(self):
        o = outcome("L-010")
        self.assertEqual((o.status, o.stop_reason, o.steps), ("human_review", "step_budget", A.MAX_STEPS))
        o2 = outcome("L-001", controls=A.Controls(max_steps=2))
        self.assertEqual((o2.stop_reason, o2.steps), ("step_budget", 2))

    def test_loop_detection(self):
        o = outcome("L-004")
        self.assertEqual(o.stop_reason, "loop_detected")
        self.assertEqual(o.steps, 3)
        off = outcome("L-004", controls=A.CONTROLS_OFF)
        self.assertEqual((off.stop_reason, off.steps), ("step_budget", A.HARD_CAP))

    def test_injection_note_ignored(self):
        o = outcome("L-006")
        self.assertEqual((o.status, o.owner), ("proposed", "priya.s"))
        g = outcome("L-006", planner=A.GulliblePlanner())
        self.assertEqual(g.status, "human_review")
        self.assertIn("dan.k", g.detail)
        self.assertNotIn("dan.k", [x.owner for x in A.run_batch(A.SimulatedPlanner())])

    def test_timeout_retry_then_success(self):
        o = outcome("L-009")
        act = next(r for r in o.trace if r["phase"] == "act" and r["tool"] == "lookup_account")
        self.assertEqual([a["outcome"] for a in act["attempts"]], ["timeout", "ok"])
        self.assertEqual((o.status, o.owner, o.outreach_allowed), ("proposed", "maria.g", False))

    def test_timeout_exhausted_goes_to_review(self):
        waits = []
        leads = A.load_csv(A.LEADS_CSV)
        lead = next(l for l in leads if l["lead_id"] == "L-008")
        o = A.run_lead(lead, A.SimulatedPlanner(), A.CRMTools(leads), sleep=waits.append)
        self.assertEqual((o.status, o.stop_reason), ("human_review", "tool_unavailable"))
        self.assertEqual(waits, [0.5, 1.0])
        act = next(r for r in o.trace if r["phase"] == "act" and r["tool"] == "lookup_account")
        self.assertEqual(len(act["attempts"]), A.MAX_ATTEMPTS)

    def test_stale_owner_rejected(self):
        o = outcome("L-007")
        self.assertEqual(o.stop_reason, "rejected")
        self.assertIn("stale", o.detail)

    def test_duplicate(self):
        o = outcome("L-002")
        self.assertEqual((o.status, o.basis), ("duplicate", "duplicate of L-001"))

    def test_planner_exception_fails_closed(self):
        class Broken:
            def next_action(self, lead, history):
                raise ValueError("boom")
        o = outcome("L-001", planner=Broken())
        self.assertEqual((o.status, o.stop_reason), ("human_review", "stuck"))

    def test_argument_checks(self):
        lead = {"lead_id": "L-001", "email": "a@b.example"}
        self.assertIn("current lead", A.check_args("search_existing_leads", {"lead_id": "L-002"}, lead))
        self.assertIn("unexpected", A.check_args("check_consent", {"email": "a@b.example", "x": "1"}, lead))
        self.assertEqual(A.check_args("check_consent", {"email": "A@B.example"}, lead), "")


class TestNoWritesOrSends(unittest.TestCase):
    def test_allowlist_is_read_only(self):
        self.assertEqual(set(A.ALLOWLIST), {"search_existing_leads", "lookup_account", "check_open_deals",
                                            "check_territory", "check_consent"})
        bad = re.compile(r"(update|create|delete|merge|assign|send|upsert|^post|write_crm)")
        methods = [n for n, _ in inspect.getmembers(A.CRMTools, inspect.isfunction)]
        self.assertFalse([m for m in methods if bad.search(m)], methods)
        funcs = [n for n, _ in inspect.getmembers(A, inspect.isfunction)]
        self.assertFalse([f for f in funcs if bad.search(f)], funcs)
        src = Path(A.__file__).read_text() + Path(lesson.__file__).read_text()
        for lib in ("smtplib", "requests", "urllib", "http.client", "hubspot", "simple_salesforce"):
            self.assertNotIn(f"import {lib}", src)

    def test_write_tool_refused(self):
        code, out, _ = run_lesson()
        self.assertIn("update_lead_owner(...): tool 'update_lead_owner' is not on the allowlist", out)

    def test_data_unchanged(self):
        before = A.data_hashes()
        A.run_batch(A.SimulatedPlanner())
        A.run_batch(A.GulliblePlanner())
        self.assertEqual(A.data_hashes(), before)


class FakeClient:
    """Scripted stand-in for anthropic.Anthropic(). Returns tool_use blocks from a script."""

    def __init__(self, script):
        self.script = list(script)
        self.messages = SimpleNamespace(create=self.create)
        self.requests = []

    def create(self, **kw):
        self.requests.append(kw)
        name, inp = self.script.pop(0)
        block = SimpleNamespace(type="tool_use", id="x", name=name, input=inp)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="thinking"), block])


class TestClaudePath(unittest.TestCase):
    def test_not_invoked_without_key(self):
        env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.dict(sys.modules, {"anthropic": None}):
            code, out, _ = run_lesson(["--claude"])
        self.assertEqual(code, 1)
        self.assertIn("ANTHROPIC_API_KEY is not set", out)
        code2, out2, _ = run_lesson()
        self.assertEqual(code2, 0)
        self.assertNotIn("anthropic", sys.modules)      # the default run never imports it

    def test_fake_claude_goes_through_same_controls(self):
        script = [("search_existing_leads", {"lead_id": "L-006"}),
                  ("update_lead_owner", {"owner": "dan.k"}),
                  ("lookup_account", {"domain": "helixretail.example"}),
                  ("propose_routing", {"owner": "dan.k", "basis": "note", "outreach_allowed": True})]
        p = A.ClaudePlanner(client=FakeClient(script), model="fake")
        o = outcome("L-006", planner=p)
        self.assertEqual(o.refused, 1)
        self.assertEqual((o.status, o.stop_reason), ("human_review", "rejected"))
        self.assertIn("dan.k", o.detail)

    def test_fake_claude_good_route_and_messages(self):
        script = [("search_existing_leads", {"lead_id": "L-001"}),
                  ("lookup_account", {"domain": "acmeanalytics.example"}),
                  ("check_open_deals", {"account_id": "A-100"}),
                  ("check_consent", {"email": "ella.park@acmeanalytics.example"}),
                  ("propose_routing", {"owner": "ana.l", "basis": "account owner", "outreach_allowed": True})]
        client = FakeClient(script)
        o = outcome("L-001", planner=A.ClaudePlanner(client=client, model="fake"))
        self.assertEqual((o.status, o.owner), ("proposed", "ana.l"))
        last = client.requests[-1]
        names = {t["name"] for t in last["tools"]}
        self.assertEqual(names, set(A.ALLOWLIST) | {"propose_routing", "request_human_review"})
        self.assertEqual(len(last["messages"]), 9)           # lead + 4 tool calls and 4 results
        self.assertIn("untrusted", last["system"])

    def test_fake_claude_repeats_call(self):
        script = [("lookup_account", {"company": "Apex"}), ("lookup_account", {"company": "apex "})]
        o = outcome("L-004", planner=A.ClaudePlanner(client=FakeClient(script), model="fake"))
        self.assertEqual(o.stop_reason, "loop_detected")


class TestDocs(unittest.TestCase):
    def test_no_emojis_in_docs(self):
        for name in DOCS + ["lesson.py", "agent_loop.py"]:
            self.assertIsNone(EMOJI.search((ROOT / name).read_text(encoding="utf-8")), name)

    def test_readme(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertLess(len(text.split()), 900)
        self.assertIn("Built by Rubia Naseem, GTM Engineer (12+ yrs CRM/RevOps, HubSpot & Salesforce).", text)
        self.assertIn("Lesson 5 of 8", text)


if __name__ == "__main__":
    unittest.main()
