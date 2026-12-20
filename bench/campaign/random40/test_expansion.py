import csv
import io
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from random20 import draw
from random40 import expansion


class RegistrationTests(unittest.TestCase):
    def test_existing_panel_unchanged(self):
        content = expansion.plan()
        self.assertTrue(content.startswith(draw.plan()))
        expansion.verify(expansion.HERE / "schedule.csv")
        rows = list(csv.DictReader(io.StringIO(content)))
        self.assertEqual([int(r["slot"]) for r in rows], list(range(1, 121)))
        self.assertEqual(Counter(r["benchmark"] for r in rows), {"deep-swe":66, "terminal-bench-2.1":54})
        for offset in (0, 60):
            ids = lambda n: [r["task"] for r in rows[offset+n:offset+n+20]]
            self.assertEqual(ids(0), ids(20))
            self.assertEqual(ids(0), ids(40))
            self.assertEqual(len(set(ids(0))), 20)
        self.assertEqual(len(set((r["benchmark"],r["task"],r["attempt"]) for r in rows)), 120)

    def test_order_and_repeated_task(self):
        items = draw.inventory()
        self.assertEqual(expansion.groups(items), expansion.groups(items[::-1]))
        with self.assertRaises(ValueError):
            expansion.groups(items[:-1] + [items[0]])

    def test_refuse_a_changed_schedule(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"schedule.csv"
            path.write_text(expansion.plan().replace("61,", "62,", 1))
            with self.assertRaises(ValueError):
                expansion.verify(path)


class EligibilityTests(unittest.TestCase):
    def test_no_substitutions(self):
        permitted = set(expansion.eligible_slots())
        self.assertEqual(set(range(1,121)) - permitted, {70,74,79,90,94,99,110,114,119})
        self.assertEqual(len(permitted), 111)
