import unittest

from ovh159 import timing


class Timing(unittest.TestCase):
    def test_differentiates_proposals_and_recorded_changes(self):
        row = {"v": 159, "slot": 15, "calls": 9}
        result = timing.decode("flow159 15 rr.w.x.A.d.b.C.u.-", row)
        self.assertEqual(result["first_saved_edit"], 4)
        self.assertEqual(result["first_native_commit"], 7)
        self.assertIsNone(result["first_other_revision"])
        for name in ("refused", "rejected", "read_only", "no_action"):
            self.assertEqual(result[name], 1)
        for text in (
            "flow159 15 rr.w.x",
            "flow159 15 missing",
            "flow159 14 rr.w.x.A.d.b.C.u.-",
            "flow159 15 rr.w.x.A.d.b.C.u.?",
        ):
            with self.assertRaises(ValueError):
                timing.decode(text, row)

    def test_cohorts(self):
        rows = timing.public()
        self.assertIn("OpenHands SDK | Succès | 23 | 26 | 15 | 5 | 1 |", rows)
        self.assertIn("mini-swe-agent | Succès | 16 | 16 | 5 | 0 | 0 |", rows)

    def test_matched_cohorts(self):
        text = timing.within_task()
        self.assertIn("OpenHands SDK | 9 | Édition | 31,17 | 36,17 | 6/9", text)
        self.assertIn("mini-swe-agent | 6 | Édition | 18,83 | 17,67 | 1/6", text)
        self.assertIn("54,11 | 48,83 | 2/9", text)
        self.assertIn("28,83 | 38,75 | 5/6", text)
