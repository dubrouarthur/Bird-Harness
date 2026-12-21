"""Actual historical denominators, synthetic H159 grades, no inference."""

import unittest

from ovh159 import paired

HISTORY = paired.p.experiments()


def example(i):
    source = HISTORY[119][i]
    return {
        "v": 159,
        "revision": paired.p.PILOTS.get(159, "f" * 40),
        "slot": i,
        "benchmark": "deep-swe",
        "task": source["task"],
        "attempt": "1",
        "reward": 0,
        "calls": 3,
        "nano": 1_000_000,
        "input": 14,
        "output": 20,
        "elapsed": 1,
        "local_loopback": True,
        "host_pin_expanded": (i == 12),
        "patch": 3,
        "digest": "a" * 64,
        "f2p_total": source["f2p_total"],
        "f2p_passed": 0,
        "p2p_total": source["p2p_total"],
        "p2p_passed": 0,
    }


class PairedDeepSWE(unittest.TestCase):
    def test_empty_and_unpaired_never_score(self):
        for rows in ([], [example(3)]):
            txt = paired.render(rows)
            self.assertIn("0/108", txt)
            self.assertIn("No comparison yet", txt)
            self.assertNotIn("| H159", txt)
            self.assertNotIn("rank", txt)

    def test_one_common_task_excludes_other_calls_and_cost(self):
        txt = paired.render([example(3), example(15)])
        self.assertIn("2/11", txt)
        self.assertIn("1/108", txt)
        self.assertIn("| H159 | 0/1 | 3 | 0.001000 |", txt)
        self.assertIn("| OpenHands SDK | 1/1 | 70 | 0.017917 |", txt)
        self.assertIn("| mini-swe-agent | 1/1 | 49 | 0.009130 |", txt)
        self.assertNotIn("rank", txt)
        self.assertNotIn("/26", txt)

    def test_historical_totals_and_ties_only_on_complete_intersection(self):
        rows = [example(i) for i in sorted(paired.DRAW)]
        short = paired.render(rows[:-1], en=False)
        self.assertIn("9/108", short)
        self.assertNotIn("Rang local", short)
        full = paired.render(rows, en=False)
        self.assertIn("11/11", full)
        self.assertIn("10/108", full)
        self.assertIn("Hors classement officiel", full)
        self.assertIn("| H159 | 0/10 | 30 | 0.010000 | 26/26 |", full)
        self.assertIn("| H147 | 1/10 | 2323 | 0.903237 | =25/26 |", full)
        self.assertIn("| H117 | 4/10 | 2689 | 1.467251 | =17/26 |", full)
        self.assertIn("| OpenHands SDK | 9/10 | 1154 | 0.488576 | 1/26 |", full)
        self.assertIn("| mini-swe-agent | 5/10 | 893 | 0.286986 | =9/26 |", full)
        self.assertEqual(full, paired.render(reversed(rows), en=False))

    def test_cannot_mix_or_rescore(self):
        for change in (
            {"slot": 15},
            {"v": 147},
            {"attempt": "2"},
            {"reward": None},
            {"local_loopback": False},
            {"host_pin_expanded": True},
            {"reward": 1},
            {"revision": paired.p.PILOTS[117]},
            {"revision": "b" * 40},
            {"f2p_total": 10000},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                paired.render([example(15), {**example(7), **change}])
