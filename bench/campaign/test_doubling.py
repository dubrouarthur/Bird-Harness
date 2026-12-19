import unittest

from doubling import ADDITIONS, ROOT, SIZES, TASKS, manifest, measure, plan, publish
from evolution import read


class PanelSizes(unittest.TestCase):
    def test_exact_schedule_and_locked_names(self):
        names = {t: benchmark for _, benchmark, _, t in manifest()}
        self.assertEqual(len(names), 195)
        previous = []
        for n, m in SIZES:
            rows = plan(n+m)
            self.assertEqual(rows[:len(previous)], previous)
            self.assertEqual(len(rows), min(2*len(previous), 195) if previous else 6)
            self.assertEqual(sum(names[t] == "deep-swe" for t in rows), m)
            previous = rows
        self.assertEqual(plan(12), [*TASKS, *ADDITIONS])
        self.assertEqual((ROOT/"doubling.csv").read_text(), publish())

    def test_exact_attempts(self):
        rows = read("six_tasks/trials.csv")
        self.assertEqual(measure(rows, 6)["missing"], 0)
        self.assertEqual(measure(rows, 12)["missing"], 18)
        self.assertEqual(measure(rows, 195)["missing"], 567)
        self.assertEqual(measure([dict(rows[0], verdict="infra"), *rows[1:]], 6)["complete_tasks"], 5)
        for key, value in (("task", ADDITIONS[0]), ("candidate", "different"), ("model", "different")):
            with self.assertRaises(ValueError):
                measure([{**rows[0], key: value}, *rows[1:]], 6)
        with self.assertRaises(ValueError):
            measure([*rows, rows[0]], 6)
