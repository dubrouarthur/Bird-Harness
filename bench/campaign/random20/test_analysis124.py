"""Regression cases for separate exploratory repeats and the action controls."""
import unittest

from random20 import analysis124 as a
from random20 import paired88 as p


class Stability(unittest.TestCase):
    def test_comparison_population(self):
        rows = a.observations()
        self.assertEqual(len(rows), 396)
        self.assertEqual(a.compare(rows, "authored_early")[0], 82)
        restricted = [r for r in rows if r["test_edits"]]
        n, passed, failed, _ = a.compare(restricted, "authored_early")
        self.assertEqual(n, 65)
        self.assertAlmostEqual(passed, failed)
        n, won, lost, _ = a.compare(rows, "suite_actions", ratio=1.25)
        self.assertEqual(n, 58)
        self.assertEqual((round(won, 2), round(lost, 2)), (10.22, 10.20))

    def test_repeats_are_not_new_tasks_or_replacement_first_attempts(self):
        base = dict(reward=0, f2p_passed=0, f2p_total=2, p2p_passed=214,
                    p2p_total=214, nano=100000000, calls=90)
        data = {117: {14: dict(base, **p.PLAN[14])}, 120: {14: dict(base, **p.PLAN[14])}}
        initial = p.against_stable(data, True)
        self.assertFalse(p.kgateway_repeats(data, True))
        data[117][54] = dict(base, **p.PLAN[54], reward=1, f2p_passed=2)
        for en in (True, False):
            rows = p.kgateway_repeats(data, en)
            self.assertIn("| H117 | 0/2 · 214/214 | — | 2/2 · 214/214 | 1/2 | 180 | 0.2000 |", rows)
        self.assertEqual(initial, p.against_stable(data, True))
        data[117][54]["attempt"] = "2"
        with self.assertRaisesRegex(ValueError, "kgateway"):
            p.kgateway_repeats(data, True)
        data[117][54].update(attempt="3", p2p_total=215)
        with self.assertRaisesRegex(ValueError, "kgateway"):
            p.kgateway_repeats(data, False)
