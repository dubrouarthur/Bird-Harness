"""Diagnostics for an incomplete sample and an independent offline rehearsal."""
import csv
from decimal import Decimal
from pathlib import Path
import unittest

from random20.results import task_means, read

HERE = Path(__file__).parent


def rows(name):
    with (HERE / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class TaskMeans(unittest.TestCase):
    def test_partial(self):
        for series, terminal, deep in ((35, 25/54, 1/33), (52, 11/27, 0)):
            rates = task_means(read(HERE / f"trials{series}.csv"))
            self.assertAlmostEqual(float(rates["terminal-bench-2.1"]), terminal)
            self.assertAlmostEqual(float(rates["deep-swe"]), deep)
            self.assertAlmostEqual(float(rates["overall"]), (terminal + deep) / 2)

    def test_empty_and_duplicate(self):
        valid = read(HERE / "trials52.csv")
        with self.assertRaises(ValueError):
            task_means([valid[0], valid[0]])
        with self.assertRaises(ValueError):
            task_means([{**valid[0], "status": "cancel"}])
        self.assertIsNone(task_means([])["overall"])
        self.assertIsNone(task_means([valid[0]])["overall"])

    def test_unequal_attempts(self):
        items = [dict(benchmark="deep-swe", task=name, attempt=str(i+1), status=status)
                 for name, statuses in [("alpha", ["pass", "infra"]), ("beta", ["fail"]*3)]
                 for i, status in enumerate(statuses)]
        self.assertEqual(task_means(items)["deep-swe"], Decimal("0.5"))

    def test_same_plans(self):
        pairs = rows("replay72.csv")
        self.assertEqual(len(pairs), 18)
        for old, new in zip(pairs[:9], pairs[9:], strict=True):
            self.assertEqual((old["version"], new["version"]), ("71", "72"))
            for k in ("scenario", "plan", "proposed", "test", "correct", "commit", "stop"):
                self.assertEqual(old[k], new[k])
            if old["scenario"] == "premature":
                self.assertEqual((old["gap"], new["gap"], new["test"]), ("0", "1", "0"))
            else:
                self.assertEqual(old["gap"], new["gap"])
            if old["scenario"] == "short":
                self.assertEqual((old["shell"], new["shell"]), ("13", "17"))

    def test_context_pressure(self):
        data = rows("pressure72.csv")
        self.assertEqual(len(data), 6)
        for version, totals in [("71", (435, 87, 295, 414, 3249339)), ("72", (435, 45, 327, 414, 3329881))]:
            subset = [r for r in data if r["version"] == version]
            self.assertEqual({r["lines"] for r in subset}, {"8", "20", "44"})
            self.assertTrue(all(r["hard"] == "0" and r["reads"] == "144" for r in subset))
            self.assertEqual(tuple(sum(int(r[k]) for r in subset)
                                   for k in ("frames", "soft", "after7", "eligible", "tokens")), totals)
