"""Frozen first attempts only. No raw action text is needed."""

from unittest import TestCase

from random20 import paired88

if __package__:
    from . import overlap139 as audit
else:
    import overlap139 as audit


class Overlap(TestCase):
    def setUp(self):
        self.arms = paired88.experiments()

    def test_paired_scope(self):
        report, higher, change = audit.summary(audit.samples(self.arms))
        self.assertEqual(higher, 10)
        self.assertAlmostEqual(float(change * 100), 6.256, places=3)
        for group, slots, expected in [
            (
                (1, 0),
                [3, 10, 14, 19],
                [
                    (4, 1309, 706165520, 12131, 3734, 138),
                    (0, 1459, 721214696, 11755, 5255, 197),
                ],
            ),
            (
                (0, 0),
                [4, 7, 9, 12, 17, 18],
                [
                    (0, 1757, 846964960, 11313, 5232, 438),
                    (0, 1425, 555501624, 4426, 1265, 428),
                ],
            ),
            (
                (0, 1),
                [15],
                [(0, 222, 76498428, 1661, 60, 20), (1, 233, 73481948, 1194, 75, 28)],
            ),
            (
                "all",
                [3, 4, 7, 9, 10, 12, 14, 15, 17, 18, 19],
                [
                    (4, 3288, 1629628908, 25105, 9026, 596),
                    (1, 3117, 1350198268, 17375, 6595, 653),
                ],
            ),
        ]:
            subset, totals = report[group]
            self.assertEqual(slots, subset)
            self.assertEqual([tuple(totals[v].values()) for v in (119, 120)], expected)

    def test_sparse_measures(self):
        for key, counter, n, expected in [
            ("counters", "revision_events", 10, (248, 152)),
            ("counters", "revision_probes", 10, (12, 10)),
            ("counters", "revision_reviews", 4, (6, 4)),
            ("tools", "err_project_edit", 8, (22, 21)),
        ]:
            slots, totals = audit.observed_pairs(self.arms, key, counter)
            self.assertEqual((len(slots), totals), (n, expected))

    def test_wrong_profile(self):
        row = self.arms[120][3]
        for diff in (
            {"attempt": "2"},
            {"local_loopback": False},
            {"revision": "other"},
            {"reward": None},
            {"counters": {"new_rows": 1, "source_rows": 0}},
            {"counters": {"new_rows": 7, "source_rows": 4}},
        ):
            self.arms[120][3] = row | diff
            with self.assertRaises(ValueError):
                audit.samples(self.arms)
        del self.arms[120][3]
        with self.assertRaises(ValueError):
            audit.samples(self.arms)
