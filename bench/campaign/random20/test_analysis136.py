"""No network, no credentials and no task content."""
import json
import runpy
import tempfile
import unittest
from pathlib import Path

from random20 import analysis136, markers136, paired88, phase_trace134, transport132


def step(key, command, name="bash"):
    return {"tool_calls": [{"function_name": name, "tool_call_id": key, "arguments": {"command": command}}],
            "observation": {"results": [{"source_call_id": key, "content": "private-result"}]}}


class Study(unittest.TestCase):
    def test_pinned_counts(self):
        rows = analysis136.public()
        self.assertEqual(analysis136.summary(rows), (165, 2644, 2082, 695, 133, 47, 44, 64, 45, 130, 121))
        self.assertEqual(len({r["sha256"] for r in rows}), 165)
        self.assertEqual(len({(r["harness"], r["slot"], r["attempt"]) for r in rows}), 165)

    def test_separate_ledger(self):
        totals, unseen = analysis136.audit()
        self.assertEqual(len(unseen), 17)
        for key, expected in (("graded", (16, 1941, 901535308)), ("partial", (7, 677, 241022116))):
            self.assertEqual(tuple(totals[key, k] for k in ("slots", "calls", "nano")), expected)

    def test_reject_duplicate_wrong_receipt_or_invented_grade(self):
        partial = paired88.pinned("interruptions136.csv", analysis136.INCOMPLETE_SHA)
        for entry in (partial[0], partial[0] | {"revision": "wrong"}, partial[0] | {"reward": 0},
                      partial[0] | {"profile_job": partial[1]["profile_job"]}):
            with self.assertRaises(ValueError):
                analysis136.ledger([], [*partial, entry] if entry == partial[0] else [entry])

    def test_distinguish_mentions_wrappers_and_grouped_turns(self):
        trial = [step("a", "rg pytest"), step("b", "python -m pytest -q"),
                 step("c", "node --test sample.test.js"), step("d", "pytest", "edit")]
        a = markers136.measure(trial)
        self.assertEqual((a["first_mention"], a["first_command"]), (1, 2))
        self.assertEqual((a["last_mention"], a["last_command"]), (2, 3))
        self.assertEqual((a["mention_only"], a["command_only"]), (1, 1))
        trial[0]["tool_calls"] += trial.pop(1)["tool_calls"]
        self.assertEqual(markers136.measure(trial)["first_command"], 1)

    def test_injected_counter_parity_and_missing_observation(self):
        stub = """def go(d):
   if any(x.get('function',{}).get('name')=='project_commit' for x in data.get('tools',[])):m['submit_offered']=1
   if x:
    trajectory=P(d)/'t.json'
    m['counters']=outcome['work_counters']
""" + transport132.HISTORICAL + "\n"
        for on in (True, False):
            source = phase_trace134.instrument(transport132.instrument(transport132.install(stub, counters=on)))
            observed = markers136.instrument(source)
            compile(observed, "<probe>", "exec")
            for unsupported in (stub, observed, source + source):
                with self.assertRaises(ValueError):
                    markers136.instrument(unsupported)
            # Execute only the observer definitions of our local test fixture.
            from textwrap import dedent
            definitions = observed[observed.index("    def phase_counts134("):observed.index("    m.update(trace_counts132(")]
            with tempfile.TemporaryDirectory() as tmp:
                module = Path(tmp, "observer.py")
                module.write_text(dedent(definitions))
                ns = runpy.run_path(str(module))
                path = Path(tmp, "t.json")
                obs = ns["trace_counts132"]
                steps = [step("a", "rg pytest private-text", "project_run"),
                         step("b", "node --test foo.test.js", "project_run")]
                data = {"schema_version": "ATIF-v1.8", "steps": steps}
                path.write_text(json.dumps(data))
                measured = obs(path)
                self.assertEqual(measured["test_markers136"], markers136.measure(
                    [step("a", "rg pytest private-text"), step("b", "node --test foo.test.js")]))
                self.assertNotIn("private", str(measured))
                steps[0]["observation"]["results"].clear()
                path.write_text(json.dumps(data))
                self.assertNotIn("test_markers136", obs(path))
