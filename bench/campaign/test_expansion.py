import csv
import unittest

import expansion as ex


class Coverage(unittest.TestCase):
    def test_strictly_nested(self):
        old = set()
        for stage, tasks in ex.panels().items():
            self.assertLess(old, set(tasks))
            self.assertEqual(len(tasks), sum(ex.STAGES[stage]))
            old = set(tasks)
        self.assertEqual(len(old), 195)

    def test_named_pilot(self):
        pilot = {r["task"] for r in ex.inventory() if r["pilot"] == "1"}
        self.assertTrue(pilot.issubset(ex.panels()["pilot-plus"]))
        exposed = {r["task"] for r in ex.inventory() if r["bird_development_group"]}
        self.assertEqual(exposed, set(ex.panels()["development"]))

    def test_controls(self):
        for benchmark in (ex.TB, ex.SWE):
            with (ex.ROOT / f"qwen-{benchmark}.csv").open() as f:
                rows = list(csv.DictReader(f))
            ids = {r["task"] for r in ex.inventory() if r["benchmark"] == benchmark}
            self.assertEqual({r["task"] for r in rows}, ids)
            self.assertTrue(all(len(r) == 26 and all(v in "0123" for k, v in r.items() if k != "task") for r in rows))

    def test_failures_count_but_regression_only_and_infra_do_not(self):
        valid = ex.panels()["development"]
        rows = [dict(task=valid[i], attempt="1", candidate="rev", model="q", effort="high", protocol="p", verdict=v)
                for i, v in enumerate(("pass", "fail", "diagnostic", "infra"))]
        rows.append(dict(rows[0], attempt="2"))
        report = ex.audit(rows, "development")
        self.assertEqual(report["attempted_tasks"], 3)
        self.assertEqual(report["scored_tasks"], 2)
        self.assertEqual(report["remaining_to_585"], 582)
        for override in ({}, {"candidate": "different", "attempt": "3"}, {"task": "missing"}, {"attempt": "4"}):
            with self.assertRaises(ValueError):
                ex.audit([*rows, dict(rows[0], **override)], "development")
