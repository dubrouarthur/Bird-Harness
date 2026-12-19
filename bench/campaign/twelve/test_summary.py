"""Offline checks. Mutations of series 32 below are validation inputs only."""
import csv
import hashlib
import unittest
from decimal import Decimal
from xml.etree import ElementTree

from . import summary as s


class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = s.read(s.baseline_path())

    def test_baseline(self):
        self.assertEqual(hashlib.sha256(s.baseline_path().read_bytes()).hexdigest(), s.BASE_SHA256)
        s.check(self.old, s.COMMON, s.BASE)
        g = s.group(self.old, s.COMMON, 32, "common")
        self.assertEqual((g["passes"], g["trials"], g["deadlines"], g["all_three"]), (17, 18, 1, 5))
        self.assertEqual((g["calls"], g["tokens"]), (615, 8180030))

    def test_missing_duplicate_ungraded_or_inconsistent(self):
        for rows in (self.old[:-1], [self.old[0], *self.old[:-1]], self.old*2):
            with self.assertRaises(ValueError):
                s.check(rows, s.COMMON, s.BASE)
        for changes in ({"attempt": "4"}, {"candidate": s.CANDIDATE}, {"model": "other"}, {"effort": "low"},
                        {"protocol": "other"}, {"snapshot_sha256": ""}, {"verdict": "infra"}, {"calls": "0"},
                        {"usd_with_reserves": "NaN"}, {"usd_with_reserves": "0.213"}, {"seconds": "nan"},
                        {"seconds": "901"}, {"prompt_tokens": "99999999999"}, {"output_tokens": "-1"},
                        {"stop": "budget"}, {"stop": "local_deadline", "seconds": "900"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                s.check([{**self.old[0], **changes}, *self.old[1:]], s.COMMON, s.BASE)
        with self.assertRaises(ValueError):
            s.check([{**r, "usd_with_reserves": "0.100"} for r in self.old], s.COMMON, s.BASE)

    def test_paired_blocks(self):
        rows = s.effects(self.old, list(reversed(self.old)))
        self.assertEqual(len(rows), 5)
        for row in rows:
            self.assertEqual(row["paired_task_draws"], 6**6)
            self.assertTrue(all(float(row[k]) == 0 for k in ("delta", "p025", "p975")))

    def test_frozen_plan(self):
        with (s.baseline_path().parent.parent / "doubling.csv").open(newline="", encoding="utf-8") as f:
            names = tuple(r["task"] for r in csv.DictReader(f) if int(r["first_panel_size"]) <= 12)
        self.assertEqual(names, s.TASKS)
        self.assertEqual((len(s.COMMON), len(s.ADDED)), (6, 6))

    def test_published_data(self):
        new = s.read(s.HERE / "trials.csv")
        out = s.results(self.old, new)
        for name, body in out.items():
            self.assertEqual((s.HERE / name).read_bytes(), body.encode())
        self.assertEqual(ElementTree.fromstring(out["progress.svg"]).tag, "{http://www.w3.org/2000/svg}svg")
        before, after, added, total = s.compare(self.old, new)
        self.assertEqual((before["trials"], after["trials"], added["trials"], total["trials"]), (18, 18, 18, 36))
        for key in ("trials", "passes", "all_three", "deadlines", "budget_stops", "usd", "calls", "tokens"):
            self.assertEqual(Decimal(total[key]), Decimal(after[key]) + Decimal(added[key]))
        self.assertEqual((added["local_70_30"], total["local_70_30"]), ("", ""))
        self.assertTrue(before["local_70_30"] and after["local_70_30"])
