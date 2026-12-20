"""Recompute the decomposition against one reference and the unused work signal."""
import csv
import unittest
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

BASE = Path(__file__).resolve().parent


def read(name):
    with (BASE / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def trials(version, benchmark):
    rows = read(f"trials{version}.csv")
    return {r["slot"]: r for r in rows if r["benchmark"] == benchmark and r["status"] in {"pass", "fail"}}


class GapAudit(unittest.TestCase):
    def test_same_harness_same_tasks(self):
        totals = Counter()
        delta = {}
        for bench, count, wins, ref in (("terminal-bench-2.1", 21, 8, 13), ("deep-swe", 27, 0, 20)):
            common = None
            for build in (35, 52):
                rows = trials(build, bench)
                counts = Counter(r["task"] for r in rows.values())
                full = {name for name, n in counts.items() if n == 3}
                common = full if common is None else common & full
            self.assertEqual(len(common)*3, count)
            self.assertEqual(sum(r["status"] == "pass" for r in rows.values() if r["task"] in common), wins)
            if bench == "deep-swe":
                sizes = {r["slot"]: int(r["patch_bytes"]) for r in read("delivery52.csv")}
                self.assertEqual(sum(not sizes[i] for i, r in rows.items() if r["task"] in common), 24)
            public = [r for r in read(f"../qwen-{bench}.csv") if r["task"] in common]
            self.assertEqual(Counter(r["task"] for r in public), Counter(common))
            for harness in set(public[0]) - {"task"}:
                val = sum(int(r[harness]) for r in public)
                totals[harness] += Fraction(val, count*2)
                if harness == "deepseek-harness":
                    self.assertEqual(val, ref)
                    delta[bench] = Fraction(val-wins, count*2)
        self.assertEqual(len(totals), 25)
        self.assertEqual(max(totals.values()), totals["deepseek-harness"])
        self.assertEqual(round(float(100 * sum(delta.values())), 2), 48.94)
        self.assertEqual(round(float(100 * delta["deep-swe"] / sum(delta.values())), 2), 75.68)
        self.assertLess((Fraction(8, 21)+Fraction(24, 27))/2, max(totals.values()))

    def test_edits_without_delivery(self):
        rows = trials(52, "deep-swe")
        logs = {r["slot"]: r for r in read("delivery52.csv")}
        git = {r["slot"]: r for r in read("local-git52.csv")}
        self.assertEqual(len(rows), 31)
        stalled = [i for i in rows if logs[i]["patch_bytes"] == "0" and logs[i]["git_last"] == "dirty"
                   and logs[i]["detail"] == "idle" and int(logs[i]["accepted_edits"]) > 0
                   and git[i]["mention"] == "0"]
        self.assertEqual((len(stalled), len({rows[i]["task"] for i in stalled})), (19, 10))
        for ids, calls, usd in [(stalled, 2893, "0.844791564"), (rows, 4268, "1.220816080")]:
            self.assertEqual(sum(int(rows[i]["calls"]) for i in ids), calls)
            self.assertEqual(sum(Decimal(rows[i]["usd"]) for i in ids), Decimal(usd))
