import csv
import io
import unittest
from collections import Counter

from random20 import draw


class Registered(unittest.TestCase):
    def test_population(self):
        draw.check()
        rows = draw.inventory()
        self.assertEqual(draw.draw(rows), draw.draw(rows[::-1]))
        self.assertEqual(len(set(draw.draw(rows))), 20)
        for bench, (total, count) in draw.SIZES.items():
            self.assertGreaterEqual(10 * count, total)
            self.assertEqual(sum(b == bench for b, _ in draw.draw(rows)), count)
            with (draw.HERE.parent / f"qwen-{bench}.csv").open() as f:
                self.assertEqual({r["task"] for r in csv.DictReader(f)}, {t for b, t in rows if b == bench})

    def test_schedule(self):
        trials = list(csv.DictReader(io.StringIO(draw.plan())))
        self.assertEqual([int(t['slot']) for t in trials], list(range(1, 61)))
        self.assertEqual(Counter(t["attempt"] for t in trials), {"1": 20, "2": 20, "3": 20})
        self.assertEqual(len(set((t['task'], t['attempt']) for t in trials)), 60)
        rows = draw.inventory()
        for bad in (rows[:-1], [rows[0], *rows[:-1]], [('unknown', 'not-a-task'), *rows[1:]]):
            with self.assertRaises(ValueError):
                draw.draw(bad)
