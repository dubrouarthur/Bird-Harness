import csv
import unittest
from fractions import Fraction

from random20 import live79


class Progress(unittest.TestCase):
    def test_scored(self):
        panel, rows = live79.snapshot("graded79.csv")
        self.assertEqual(len(panel), 26)
        self.assertEqual(len(panel[live79.BIRD]), len(rows))
        self.assertEqual((live79.HERE / "progress79.md").read_text(), live79.report())
        with (live79.HERE / "checks79.csv").open() as f:
            evidence = {x["slot"]: x for x in csv.DictReader(f)}
        for r in rows:
            x = evidence[r["slot"]]
            if r["benchmark"] == "terminal-bench-2.1":
                self.assertGreater(int(x["tests"]), 0)
                self.assertEqual(
                    int(x["passed"]) == int(x["tests"]), r["status"] == "pass"
                )
            else:
                self.assertGreater(int(x["f2p_total"]), 0)
                self.assertEqual(
                    (
                        int(x["f2p_passed"]) == int(x["f2p_total"])
                        and int(x["p2p_passed"]) == int(x["p2p_total"])
                    ),
                    r["status"] == "pass",
                )

    def test_later_matched_snapshot(self):
        panel, rows = live79.snapshot()
        self.assertEqual((panel, rows), live79.snapshot("matched79.csv"))
        with (live79.HERE / "trials52.csv").open() as f:
            before = {x["slot"]: x for x in csv.DictReader(f)}
        self.assertEqual(len(rows), 10)
        previous = [before[x["slot"]] for x in rows]
        for x, y in zip(rows, previous, strict=True):
            for key in ("benchmark", "task", "attempt"):
                self.assertEqual(x[key], y[key])
        for batch, calls in ((previous, 567), (rows, 1847)):
            self.assertEqual(sum(r["status"] == "pass" for r in batch), 3)
            self.assertEqual(sum(int(r["calls"]) for r in batch), calls)
        for suite, rank in (("terminal-bench-2.1", (4, 9)), ("deep-swe", (25, 2))):
            selected = [int(x["slot"]) for x in rows if x["benchmark"] == suite]
            self.assertEqual(len(selected), 5)
            self.assertEqual(live79.position(panel, selected), rank)
        for english in (True, False):
            brief = "\n".join(live79.brief(english, "campaign"))
            self.assertIn("10/60", brief)
            self.assertIn("sessions81.md", brief)

    def test_exact_ties(self):
        good = {1: ("pass", 10), 2: ("pass", 8)}
        bad = {1: ("pass", 9), 2: ("fail", 10)}
        panel = {"x": good, "y": bad, live79.BIRD: bad}
        self.assertEqual(live79.position(panel, [1, 2]), (2, 2))
        self.assertEqual(live79.position(panel, [1]), (1, 3))

    def test_task_balanced(self):
        rows = {1: ("pass", 42), 21: ("pass", 10), 2: ("fail", 5)}
        self.assertEqual(live79.metrics(rows, [1, 21, 2]), (Fraction(1, 2), 2, 57))

    def test_grouped(self):
        def read(name):
            with (live79.HERE / name).open() as f:
                return list(csv.DictReader(f))

        before, after = read("anchors79.csv"), read("anchors80.csv")
        self.assertEqual(len(before), 15)
        for a, b in zip(before, after, strict=True):
            for k in ("batch", "files", "lines", "requests"):
                self.assertEqual(a[k], b[k])
            if a["batch"] == "1":
                self.assertEqual(a, b)
            self.assertGreaterEqual(int(b["markers"]), int(a["markers"]))
        for version, proofs, advice in ((79, 0, 6), (80, 3, 0)):
            rows = read(f"receipts{version}.csv")
            self.assertEqual(
                [
                    sum(int(r[k]) for r in rows)
                    for k in ("calls", "commits", "proof", "repeated_advice", "refused")
                ],
                [95, 6, proofs, advice, 6],
            )
