import unittest
from . import diagnose as d, summary as s, deepswe as ds


class Audit(unittest.TestCase):
    def test_accounting(self):
        counts, groups = d.frozen()
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups["x", "rr"].total(), 13)
        self.assertEqual(
            (counts["graded"], counts["forecast_diff"], counts["truncated"]), (16, 0, 6)
        )
        self.assertEqual(counts["open_gap_success"], 1)
        self.assertEqual(counts["no_gap_failure"], 2)
        self.assertEqual((s.BASE / "results.md").read_text(), d.render())

    def test_corruption(self):
        data = s.frozen()
        calls = d.load("decisions.csv", d.REQUESTS)
        notes = d.load("signals.csv", d.SIGNALS)
        for requests, signals in (
            (calls[1:], notes),
            (calls, notes + notes[:1]),
            (calls, notes[1:]),
            ([{**calls[0], "input_tokens": "0"}, *calls[1:]], notes),
        ):
            with self.assertRaises(ValueError):
                d.audit(data, requests, signals)

    def test_matched_deepswe(self):
        table, missing, totals = ds.paired()
        self.assertEqual(table[147]["parts"], [(0, 974), (0, 1224), (1, 125)])
        self.assertEqual(table["openhands-sdk"]["repeats"], [9, 7, 5])
        self.assertEqual(table["mini-swe-agent"]["repeats"], [5, 3, 6])
        self.assertEqual(table[117]["wins"], 4)
        self.assertEqual(missing[1], 2)
        self.assertEqual(totals["f2p_total"] - totals["f2p_passed"], 61)
        self.assertEqual((s.BASE / "deepswe.md").read_text(), ds.render())


class Intervention(unittest.TestCase):
    def test_constant_advice_matches_hybrid(self):
        from .intervention import compare_policy
        from collections import Counter

        seen = []

        def fixed(prefix):
            seen.append(prefix)
            return "edit"

        stats = compare_policy(fixed)
        self.assertEqual(
            stats, dict(eligible=16, different_label=0, different_guidance=0)
        )
        self.assertEqual(Counter(seen), {("f", "x", "rr"): 3, ("x", "rr"): 13})
        self.assertEqual(compare_policy(lambda _: "read")["different_guidance"], 16)
        with self.assertRaises(ValueError):
            compare_policy(lambda _: "stop")
