"""Double-check tool counters against the frozen trial IDs and outcome tables."""
from collections import Counter
import csv
from pathlib import Path
import re
from statistics import median
import unittest

BASE = Path(__file__).resolve().parent


def read(name):
    with (BASE / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


class DeliveryComparison(unittest.TestCase):
    def test_fixed_selection(self):
        trials = {r["slot"]: r for r in read("trials52.csv") if r["benchmark"] == "deep-swe"}
        usable = {s for s, r in trials.items() if r["status"] in ("pass", "fail")}
        counts = Counter(trials[s]["task"] for s in usable)
        complete = {s for s in usable if counts[trials[s]["task"]] == 3}
        self.assertEqual((len(trials), len(usable), len(complete)), (33, 31, 27))
        local = read("local-git52.csv")
        self.assertEqual(Counter(r["slot"] for r in local), Counter(usable))
        delivery = {r["slot"]: r for r in read("delivery52.csv")}
        for r in local:
            slot = r["slot"]
            self.assertEqual((r["calls"], r["verdict"]), (trials[slot]["calls"], trials[slot]["status"]))
            self.assertEqual(r["patch_bytes"], delivery[slot]["patch_bytes"])
        self.assertEqual({r["slot"] for r in local if int(r["mention"])}, {"7", "15", "37", "58"})
        self.assertEqual({r["slot"] for r in local if int(r["patch_bytes"])}, {"7", "15", "58"})
        self.assertEqual(sum(r["git_last"] == "dirty" and r["patch_bytes"] == "0"
                             for r in delivery.values()), 22)
        public = read("public-git.csv")
        self.assertEqual(len(public), 99)
        self.assertEqual(len({r["fingerprint"] for r in public}), 99)
        for r in public:
            self.assertRegex(r["fingerprint"], re.compile(r"^[0-9a-f]{64}$"))
            self.assertIn(r["verdict"], {"pass", "fail"})
            self.assertTrue(all(int(r[name]) >= 1 for name in ("suite", "review")))
        controls = read("../qwen-deep-swe.csv")
        names = set(controls[0]) - {"task"}
        self.assertEqual((len(names), len(controls)), (25, 108))
        top = sorted(names, key=lambda h: -sum(int(r[h]) for r in controls))[:3]
        self.assertEqual(top, ["deepseek-harness", "claude-code", "grok-build"])
        answers = {"deepseek-harness": (20, 114, 26, 16, 30, 1),
                   "claude-code": (13, 96, 21, 19, 24, 14),
                   "grok-build": (17, 142, 27, 23, 30, 4),
                   "bird": (0, 131, 4, 0, 4, 26)}
        rates = {h: sum(int(r[h]) for r in controls if counts[r["task"]] == 3) for h in names}
        for h, expected in answers.items():
            data = local if h == "bird" else [r for r in public if r["harness"] == h]
            if h != "bird":
                self.assertEqual(Counter(r["slot"] for r in data), Counter(trials.keys()))
                wins = Counter(trials[r["slot"]]["task"] for r in data if r["verdict"] == "pass")
                self.assertEqual({r["task"]: int(r[h]) for r in controls if r["task"] in counts},
                                 {task: wins[task] for task in counts})
            group = [r for r in data if r["slot"] in complete]
            solved = sum(r["verdict"] == "pass" for r in group)
            metrics = (solved, median(int(r["calls"]) for r in group),
                       sum(int(r["mention"]) > 0 for r in group),
                       sum(int(r.get("joined", 0)) > 0 for r in group),
                       sum(int(r["mention"]) > 0 for r in data if r["slot"] in usable),
                       1 + sum(x > solved for x in rates.values()))
            self.assertEqual(metrics, expected)
