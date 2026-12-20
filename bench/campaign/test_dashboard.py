import csv
import unittest
from xml.etree import ElementTree

import dashboard
from random20 import results


class Dashboard(unittest.TestCase):
    def setUp(self):
        with (results.HERE / "schedule.csv").open() as f:
            self.data = [dict(r, calls="1", seconds="1.25", usd="0.001", revision="a"*40,
                              status="pass" if r["benchmark"] == "deep-swe" else "fail") for r in csv.DictReader(f)]

    def compute(self, rows):
        return results.summarize(rows, "a"*40)

    def test_population_is_not_the_number_of_attempts(self):
        r = self.compute(self.data)["overall"]
        self.assertEqual((r["covered"], r["size"], r["graded"], r["wins"]), (20, 195, 60, 33))
        self.assertEqual(r["rate"], .5)  # 50% per suite, not 33/60.

    def test_ungraded_omitted_including_one_pending_replicate(self):
        self.assertIsNone(self.compute([])["overall"]["rate"])
        self.assertEqual(self.compute(self.data[:40])["overall"]["covered"], 0)
        self.data[20]["status"] = "infra"
        r = self.compute(self.data)["overall"]
        self.assertEqual((r["covered"], r["graded"], r["infra"]), (19, 59, 1))
        self.assertIsNone(r["rate"])

    def test_identity_and_receipts(self):
        for key, value in (("slot", "0"), ("revision", "b"*40), ("task", "other"), ("attempt", "3"),
                           ("calls", "0"), ("usd", "-1"), ("seconds", "NaN"), ("status", "cancelled")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.compute([dict(self.data[0], **{key: value})])
        with self.assertRaises(ValueError):
            self.compute(self.data + self.data[:1])

    def test_local_reproduction(self):
        for rel, text in dashboard.generate().items():
            if rel.endswith(".svg"):
                ElementTree.fromstring(text)
            self.assertEqual((dashboard.ROOT/rel).read_bytes(), text.encode(), rel)
        for en, path in [(True, "README.md"), (False, "docs/fr.md")]:
            readme = (dashboard.ROOT.parents[1] / path)
            import os
            body = "\n".join(dashboard.readme(en, os.path.relpath(dashboard.ROOT, readme.parent)))
            section = readme.read_text().split("<!-- bird-progress -->")[1].split("<!-- /bird-progress -->")[0]
            self.assertEqual(section.strip(), body)
            self.assertLess(body.index("Bird 85 → 86"), body.index("Bird 79"))
            self.assertIn("24/26", body)
            self.assertIn("10/60", body)
            self.assertIn("comparison86-" + ("en" if en else "fr") + ".svg", body)
            self.assertNotIn("trends/score-", body)
