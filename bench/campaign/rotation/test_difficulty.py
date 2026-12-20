"""Offline checks for the released Qwen DeepSWE aggregates."""

import csv
import hashlib
import unittest
from itertools import combinations
from xml.etree import ElementTree

from rotation import difficulty as report
from rotation import plot


class DifficultyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = report.HERE / "difficulty.csv"
        with path.open(encoding="utf-8") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_population_and_totals(self):
        raw = (report.HERE / "difficulty.csv").read_bytes()
        self.assertEqual(
            hashlib.sha256(raw).hexdigest(),
            "1c525a5be2e65e582103ec681717d5be127a62f6f5e51ec45435d97b621c0634",
        )
        self.assertEqual(
            [(r["task"], r["cohort"]) for r in self.rows],
            list(report.ordered_tasks().items()),
        )
        self.assertEqual(len(self.rows), 108)
        self.assertTrue(all(r["hub_scored"] == "75" for r in self.rows))
        self.assertEqual(sum(int(r["hub_infra"]) for r in self.rows), 25)
        self.assertEqual(
            [(r["task"], r["cohort"]) for r in self.rows if r["hub_pass"] == "0"],
            [("termenv-preserve-ansi-resets", "3")],
        )
        self.assertGreaterEqual(
            min(int(r["hub_harnesses_with_pass"]) for r in self.rows[:11]), 10
        )
        values = [int(r["hub_pass"]) for r in self.rows]
        self.assertEqual(
            (sum(values[:11]), sum(values[:22]), sum(values)), (437, 868, 4211)
        )
        self.assertEqual(
            report.percentile(values, 11, 437),
            (187320463633237, 189423015065569, 344985116783580),
        )

    def test_local_scores_and_diagnostic(self):
        d = [r for r in self.rows if r["diagnostic"] == "1"]
        self.assertEqual(len(d), 3)
        self.assertEqual(sum(int(r["hub_pass"]) for r in d), 152)
        self.assertEqual(sum(int(r["hub_pass_first_attempt"]) for r in d), 48)
        for series, all_rows, diagnostic in (
            ("bird-52", (0, 31, 2), (0, 8, 1)),
            ("bird-57", (0, 3, 3), (0, 3, 0)),
        ):
            for rows, expected in [(self.rows, all_rows), (d, diagnostic)]:
                self.assertEqual(
                    tuple(
                        sum(int(r[series + "_" + k] or 0) for r in rows)
                        for k in ("pass", "scored", "infra")
                    ),
                    expected,
                )
            self.assertTrue(all(not r[series + "_scored"] for r in self.rows[11:]))

    def test_published_plot(self):
        svg = plot.render()
        self.assertEqual(
            svg, (report.HERE / "difficulty.svg").read_text(encoding="utf-8")
        )
        root = ElementTree.fromstring(svg)
        self.assertEqual(
            sum(r.get("width") == "6" for r in root.findall(".//{*}rect")), 108
        )
        fixed = root.findall(".//{*}circle")
        self.assertEqual(len(fixed), 11)
        self.assertEqual(sum(r.get("fill") == "#b9470a" for r in fixed), 3)

    def test_exact_ties(self):
        values = [0, 1, 1, 3, 3]
        sums = [sum(group) for group in combinations(values, 3)]
        for target in range(10):
            self.assertEqual(
                report.percentile(values, 3, target),
                (
                    sum(v < target for v in sums),
                    sum(v <= target for v in sums),
                    len(sums),
                ),
            )

    def test_reject_incomplete_or_inconsistent_release(self):
        common = {
            "model": "demo",
            "effort": "high",
            "benchmark": "deep-swe",
            "harness": "fixture",
        }
        cell = {**common, "board": {"n_scored": 3, "n_pass": 0, "n_infra": 1}}
        rows = [
            {
                **common,
                "task": "t",
                "attempt": a,
                "provider": "hf-endpoint",
                "verdict": "fail" if a else "infra-excluded",
            }
            for a in ("1", "2", "3", "")
        ]
        report.validate(rows, cell, {"t"})
        for bad in (rows[:-1], rows[1:], rows + [rows[0]]):
            with self.assertRaises(ValueError):
                report.validate(bad, cell, {"t"})
        for change in (
            {"provider": "other"},
            {"task": "other"},
            {"verdict": "pass"},
            {"verdict": "infra-excluded"},
            {"attempt": "4"},
        ):
            with self.assertRaises(ValueError):
                report.validate([{**rows[0], **change}, *rows[1:]], cell, {"t"})
