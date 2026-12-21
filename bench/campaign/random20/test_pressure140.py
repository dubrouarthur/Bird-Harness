"""The fixed aggregate excludes all repeats and carries no imputed result."""

from unittest import TestCase

from random20 import paired88, phase134

if __package__:
    from . import pressure140 as audit
else:
    import pressure140 as audit


class Reach(TestCase):
    def setUp(self):
        self.arms = paired88.experiments()

    def test_population(self):
        rows = list(audit.observations(self.arms))
        self.assertEqual(len(rows), 49)
        ds = phase134.SLOTS
        self.assertEqual(
            {v: {row[1] for row in rows if row[0] == v} for v in audit.VERSIONS},
            {
                117: ds - {3},
                118: ds - {4},
                119: ds,
                120: ds,
                124: {7, 9, 12, 14, 15, 18, 19},
                126: set(),
            },
        )
        self.assertEqual(
            {(v, i) for v, i, _, n, *_ in rows if n},
            {
                (117, 4),
                (117, 10),
                (118, 3),
                (119, 3),
                (119, 4),
                (119, 18),
                (120, 3),
                (120, 4),
                (120, 18),
            },
        )

    def test_totals(self):
        report = {(v, c): tuple(sums) for v, c, *sums in audit.summary(self.arms)}
        self.assertEqual(
            report["all", "all"], (49, 35, 11, 0, 2943, 12834, 6167203492, 366717)
        )
        self.assertEqual(
            report["all", "no_micro"], (40, 27, 0, 0, 2071, 8949, 3910699968, 366717)
        )
        self.assertEqual(
            report["all", "micro"], (9, 8, 11, 0, 872, 3885, 2256503524, 289255)
        )
        self.assertNotIn((126, "all"), report)

    def test_missing_trial_does_not_create_failure(self):
        del self.arms[119][3]
        rows = list(audit.observations(self.arms))
        self.assertEqual(len(rows), 48)
        self.assertEqual(sum(r[2] for r in rows), 35)

    def test_reject_profile_and_missing_fields(self):
        r = self.arms[119][3]
        for k, bad in (
            ("slot", 4),
            ("attempt", "2"),
            ("revision", "other"),
            ("submit_offered", 0),
            ("reward", None),
            ("local_loopback", False),
        ):
            with self.subTest(field=k), self.assertRaises(ValueError):
                self.arms[119][3] = {**r, k: bad}
                list(audit.observations(self.arms))
        for key in ("microcompactions", "compactions"):
            self.arms[119][3] = {
                **r,
                "counters": {k: x for k, x in r["counters"].items() if k != key},
            }
            with self.subTest(counter=key), self.assertRaises(ValueError):
                list(audit.observations(self.arms))
