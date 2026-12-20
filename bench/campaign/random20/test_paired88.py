from fractions import Fraction
import unittest
from xml.etree import ElementTree

try:
    from . import paired88 as p
except ImportError:
    import paired88 as p


class Paired(unittest.TestCase):
    def test_equal_weight_by_task_and_suite(self):
        # A three-attempt failure and a one-attempt success weigh the same.
        verdicts = {1: 0, 21: 0, 41: 0, 8: 1, 4: 1}
        self.assertEqual(p.score(verdicts, verdicts), Fraction(3, 4))

    def test_unmatched_rows_do_not_move_rank_or_cost(self):
        rows = p.read()
        _, slots = p.group(rows)
        self.assertEqual(p.panel([r for r in rows if r["slot"] in slots]), p.panel(rows))

    def test_reject_ambiguous_receipts(self):
        rows = p.read()
        with self.assertRaises(ValueError):
            p.group(rows+rows[:1])
        for k, v in (("slot", 0), ("task", ""), ("v", 85), ("revision", "x"), ("attempt", "5"),
                     ("elapsed", float("nan")), ("nano", -1), ("calls", 0), ("reward", True)):
            with self.subTest(k=k), self.assertRaises(ValueError):
                p.group([dict(rows[0], **{k:v})]+rows[1:])

    def test_no_pass_for_empty_patch_or_failed_suite(self):
        rows = p.read()
        for row in rows:
            if row["slot"] in (1, 4) and row["v"] == 87:
                row["reward"] = 1
                with self.assertRaises(ValueError):
                    p.group(rows)
                row["reward"] = 0

    def test_dashboard_artifacts(self):
        ElementTree.fromstring(p.chart())
        self.assertEqual(p.chart(), (p.HERE / "paired88.svg").read_text())
        self.assertEqual(p.details(), (p.HERE / "paired88.md").read_text())
        self.assertIn("585", p.details())
        for en in (True, False):
            self.assertIn("26", "\n".join(p.brief(en, "bench")))
