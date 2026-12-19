import unittest

from random20 import diagnostics as d, results


class Verification(unittest.TestCase):
    def setUp(self):
        self.trial = dict(slot="9", benchmark="deep-swe", status="pass")
        self.check = dict(slot="9", stop="answer", passed="5", total="5", preserved="7",
                          regressions_total="7", patch_bytes="132")

    def test_no_partial_credit(self):
        self.assertIn("9", d.validate([self.trial], [self.check]))
        for field, value in (("slot", "8"), ("patch_bytes", "0"), ("passed", "4"),
                             ("stop", "echo"), ("total", "0"), ("preserved", "6")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                d.validate([self.trial], [dict(self.check, **{field:value})])

    def test_verdict_and_stop_condition_are_independent(self):
        partial = dict(self.check, stop="no_progress", preserved="6")
        self.assertIn("9", d.validate([dict(self.trial, status="fail")], [partial]))
        with self.assertRaises(ValueError):
            d.validate([self.trial], [self.check, self.check])
        with self.assertRaises(ValueError):
            d.validate([dict(self.trial, benchmark="terminal-bench-2.1")], [self.check])
        self.assertEqual(d.validate([dict(self.trial, status="infra")], []), {})

    def test_every_registered_task_appears_exactly_once_per_version(self):
        for series, summary in results.entries():
            text = d.details(series)
            self.assertEqual(sum(r.startswith("| `") for r in text), 20)
            self.assertEqual(sum(r.count("✓ ") + r.count("× ") for r in text if r.startswith("| `")),
                             summary["overall"]["graded"])

    def test_rank_with_complete_synthetic_mixed_record(self):
        from unittest.mock import patch
        summary = {k:dict(target=1, covered=1, size=1, wins=1, graded=3, rate=1) for k in results.reference()}
        with (patch.object(results,"entries", return_value=[("35",summary)]),
              patch.object(d,"details",return_value=[])):
            self.assertEqual(results.report().count("1/26"),3)
