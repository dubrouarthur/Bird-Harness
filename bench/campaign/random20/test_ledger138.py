"""Local reconciliation of the six launch profiles, without calls to Hugging Face."""

from unittest import TestCase

from random20 import ledger138 as audit


class RecoveryLedger(TestCase):
    def setUp(self):
        self.graded, self.partial = audit.inputs()

    def test_totals_and_attempts(self):
        groups = audit.audit()
        self.assertEqual(groups["restored"], {"slots": 4, "solved": 1, "calls": 894, "nano": 328026032})
        self.assertEqual(groups["repeated"], {"slots": 6, "solved": 2, "calls": 752, "nano": 255693472})
        self.assertEqual(groups["partial"], {"slots": 1, "calls": 480, "nano": 229256332})
        self.assertEqual(sum(g["nano"] for g in groups.values()), 812975836)
        self.assertEqual(sum(g["calls"] for g in groups.values()), 2126)
        self.assertEqual(audit.ledger(self.graded[::-1], self.partial), groups)
        self.assertNotIn(14, [r["slot"] for r in self.graded])

    def test_missing_and_duplicate_receipts(self):
        for items in (self.graded[1:], [self.graded[1], *self.graded[1:]], self.graded * 2):
            with self.assertRaises(ValueError):
                audit.ledger(items, self.partial)
        for meters in ([], self.partial * 2):
            with self.assertRaises(ValueError):
                audit.ledger(self.graded, meters)

    def test_wrong_profile_grade_or_attempt(self):
        first = next(r for r in self.graded if r["slot"] == 34)
        others = [r for r in self.graded if r is not first]
        for change in (
            {"attempt": "1"},
            {"profile_job": "wrong"},
            {"revision": "wrong"},
            {"task": "wrong"},
            {"calls": first["calls"] + 1},
            {"nano": first["nano"] + 1},
            {"reward": 1 - first["reward"]},
            {"postgrade_classes": {"other": 123}},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit.ledger([first | change, *others], self.partial)

    def test_ungraded_meter_never_receives_a_verdict(self):
        for change in (
            {"reward": 0},
            {"reward": 1},
            {"source": "verdict"},
            {"slot": "7"},
            {"profile_job": "wrong"},
            {"revision": "wrong"},
            {"nano_usd": "0"},
            {"calls": "460"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit.ledger(self.graded, [self.partial[0] | change])
