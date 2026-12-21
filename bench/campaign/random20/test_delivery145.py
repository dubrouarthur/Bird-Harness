from fractions import Fraction
from unittest import TestCase

from random20 import delivery145 as report
from random20 import paired88 as p


class SharedComparison(TestCase):
    def test_first_verdict_intersection(self):
        data = p.experiments()
        scores, best = report.compare(data)
        self.assertEqual(best, Fraction(131, 180))
        self.assertEqual(scores[117]["macro"], Fraction(19, 45))
        self.assertEqual(scores[139]["macro"], Fraction(19, 60))
        self.assertEqual([r["rank"] for r in scores.values()], ["=16", "26", "24"])
        self.assertEqual(scores[139]["gains"], [13, 16])
        self.assertEqual(scores[139]["losses"], [2, 8, 11, 18])
        self.assertEqual(scores[139]["nano"], 1355267904)
        data[120][3]["nano"] += 100000000
        data[117][34]["reward"] ^= 1
        self.assertEqual(report.compare(data), (scores, best))

    def test_missing_verdict(self):
        data = p.experiments()
        del data[139][4]
        with self.assertRaises(ValueError):
            report.compare(data)

    def test_integrity(self):
        for field, invalid in (
            ("revision", p.PILOTS[117]),
            ("attempt", "2"),
            ("reward", True),
            ("task", ""),
            ("local_loopback", False),
            ("host_pin_expanded", True),
            ("p2p_total", 42),
            ("slot", 5),
        ):
            with self.subTest(field=field):
                data = p.experiments()
                data[139][4][field] = invalid
                with self.assertRaises(ValueError):
                    report.compare(data)
        data = p.experiments()
        data[120][1]["ctrf"]["tests"] += 1
        data[120][1]["ctrf"]["passed"] += 1
        with self.assertRaisesRegex(ValueError, "totals"):
            report.compare(data)

    def test_no_unscored_rank(self):
        for en in (True, False):
            lines = report.panel(p.experiments(), en, ".")
            self.assertEqual(sum(s.startswith("| H") for s in lines), 3)
            self.assertIn("19/195", " ".join(lines))
            self.assertIn("20/195", " ".join(lines))
            self.assertNotIn("| H145", " ".join(lines))

    def test_observations_cannot_replace_the_grader(self):
        data = p.experiments()
        misses = report.bird_review(data)
        self.assertEqual(len(misses), 7)
        self.assertEqual(
            [s for s, (review, _, assertion) in misses.items() if review and assertion],
            [7, 9, 10, 14, 17, 18],
        )
        self.assertEqual([s for s, (_, green, _) in misses.items() if green], [9, 18])
        data[139][9]["last_direct_green"] = data[139][9]["calls"] + 1
        with self.assertRaisesRegex(ValueError, "event sequence"):
            report.bird_review(data)

    def test_actions_only(self):
        self.assertEqual(
            report.review_study(),
            {
                "counts": (396, 391, 323, 190),
                "order": (134, 174, 15),
                "both": (80, 11, 90, 75.6, 14.4, 6.5, 21.3),
                "later": (66, 11, 37.9, 37.1, 0.8, -15.9, 18.5),
            },
        )
