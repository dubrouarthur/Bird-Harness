"""The observer reports signs in public actions, never infers independent grades."""
import unittest

from random20.analysis125 import sample
from random20.analysis124 import compare
from random20.verification125 import measure


def step(cmd, output="", *, linked=True):
    return {"tool_calls":[{"function_name":"bash", "tool_call_id":"op",
                           "arguments":{"command":cmd}}],
            "observation":{"results":[{"source_call_id":"op" if linked else "other", "content":output}]}}


WRITE = {"tool_calls":[{"function_name":"edit_file","arguments":{"path":"pkg.py"}}]}
GREEN = "12 passed in 1.2s"
DIRECT = "python3 -m pytest -q"
PIPE = DIRECT + " 2>&1 | tail -10"


class Checks(unittest.TestCase):
    def test_edit_discards_prior_signals(self):
        for history in [[step(PIPE, GREEN)], [WRITE, step(PIPE, GREEN), WRITE]]:
            row = measure(history)
            self.assertFalse(row["selected"])
            self.assertFalse(row["filtered_green"])

    def test_order_and_marker(self):
        row = measure([WRITE, step(PIPE, GREEN), step(DIRECT, GREEN)])
        self.assertEqual(row["selectors"], 1)
        self.assertTrue(row["direct_green"] and row["unfiltered_same"] and row["filtered_green"])
        reverse = measure([WRITE, step(DIRECT, GREEN), step(PIPE, GREEN)])
        self.assertTrue(reverse["mixed"])
        self.assertFalse(reverse["direct_after_filter"])
        changed = measure([WRITE, step(PIPE, GREEN), step(DIRECT+" pkg.py", GREEN)])
        self.assertTrue(changed["direct_after_filter"])
        self.assertFalse(changed["unfiltered_same"])

    def test_no_result_inference(self):
        row = measure([WRITE, step(PIPE, GREEN+"\n1 failed"),step(DIRECT,GREEN,linked=False)])
        self.assertTrue(row["seen_failure"])
        self.assertFalse(row["direct_green"] or row["filtered_green"])
        self.assertFalse(measure([WRITE,step("pytest -q && pytest tests", GREEN)])["selected"])
        row = measure([WRITE,step("cd src && pytest -q", GREEN)])
        self.assertTrue(row["unclassified"])
        self.assertFalse(row["direct"])

    def test_profile(self):
        data = sample()
        rows = [r for r in data if r["selected"]]
        self.assertEqual((len(data), len(rows)), (396, 265))
        self.assertEqual(sum(r["filtered"] for r in rows), 250)
        self.assertEqual(sum(r["mixed"] for r in rows), 0)
        self.assertEqual(sum(r["filtered_green"] for r in rows), 168)
        self.assertEqual(sum(r["passed"] for r in rows if r["filtered_green"]), 94)
        n, won, lost, _ = compare(rows, "filtered")
        self.assertEqual(n, 53)
        self.assertAlmostEqual(won, lost)
