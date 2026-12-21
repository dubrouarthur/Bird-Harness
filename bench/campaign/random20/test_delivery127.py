"""Integrity checks for the delivery vs. implementation comparison."""
import unittest

from random20 import delivery127 as d


class Diagnosis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.arm = d.p.experiments()[119]
        cls.public = d.sample()

    def test_exact_counts(self):
        r = d.diagnostic(self.arm, self.public)
        self.assertEqual((r["rank"], r["tied"], r["solved"], r["calls"]), (23, 1, 4, 3288))
        self.assertEqual((r["empty"], r["missed_new"], r["broken_old"]), (0, 7, 4))
        self.assertEqual((r["late_command"], r["early_command"]), (11, 1))
        self.assertEqual(r["openhands-sdk"], (10, 1336, 23, 12))
        self.assertEqual(r["deepseek-harness"], (9, 1412, 24, 18))
        self.assertEqual(r["claude-code"], (5, 1223, 18, 15))
        self.assertEqual(r["ofetch"], (9, 59, 8, 16, 9))

    def test_repeat_cannot_substitute_first(self):
        arm = dict(self.arm)
        arm[14] = arm[54]
        with self.assertRaisesRegex(ValueError, "mismatched trial"):
            d.diagnostic(arm, self.public)

    def test_missing_data_does_not_count_as_failure(self):
        arm = dict(self.arm)
        arm.pop(18)
        with self.assertRaisesRegex(ValueError, "incomplete first"):
            d.diagnostic(arm, self.public)

    def test_wrong_public_trial_rejected(self):
        rows = [r for r in self.public if r["harness"] != "openhands-sdk" or r["slot"] != 18]
        with self.assertRaisesRegex(ValueError, "incomplete reference"):
            d.diagnostic(self.arm, rows)

    def test_public_verdict_must_match(self):
        rows = [dict(r, passed=1-r["passed"]) if r["harness"] == "claude-code" else r for r in self.public]
        with self.assertRaisesRegex(ValueError, "public verdict mismatch"):
            d.diagnostic(self.arm, rows)
