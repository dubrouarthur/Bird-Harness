"""Cross-check the dated incident analysis against immutable trial receipts."""

import csv
import json
import unittest
from pathlib import Path

HERE = Path(__file__).parent
SLOTS = {4, 7, 9, 10, 14, 15, 17, 19}


class Audit113(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = json.loads((HERE / "receipts89.json").read_text())
        cls.bird = {(r["v"], r["slot"]): r for r in rows}
        cls.report = (HERE / "errors113.md").read_text()
        with (HERE / "public110.csv").open(newline="") as src:
            cls.public = {
                (r["harness"], int(r["slot"])): r for r in csv.DictReader(src)
            }

    def test_matched_sample_and_delivery(self):
        rows = [self.bird[107, slot] for slot in SLOTS]
        self.assertEqual(sum(r["calls"] for r in rows), 2193)
        self.assertEqual(sum(r["output"] for r in rows), 794472)
        self.assertEqual({r["slot"] for r in rows if r["reward"]}, {15, 19})
        self.assertEqual({r["slot"] for r in rows if r["dirty"]}, {4, 7})
        self.assertEqual({r["slot"] for r in rows if not r["patch"]}, {7})
        for row in rows:
            self.assertEqual(int(row["attempt"]), 1)
            self.assertEqual(row["p2p_passed"], row["p2p_total"])
            tree = row["tree_counts"]
            self.assertEqual(tree["staged"], 0)
            ref = self.public["openhands-sdk", row["slot"]]
            description = "réussi" if int(ref["solved"]) else "échec"
            (line,) = [
                s
                for s in self.report.splitlines()
                if s.startswith(f"| [{row['slot']} · {row['task']}]")
            ]
            self.assertIn(
                f"| {row['f2p_passed']}/{row['f2p_total']} | {row['p2p_passed']}/{row['p2p_total']} "
                f"| {row['patch']} | {tree['unstaged']} + {tree['untracked']} | {row['calls']} "
                f"| {ref['calls']} · {description} |",
                line,
            )

    def test_identical_scope_for_each_public_harness(self):
        for name, solved, calls in (
            ("openhands-sdk", 7, 977),
            ("deepseek-harness", 6, 1091),
        ):
            rows = [self.public[name, slot] for slot in SLOTS]
            self.assertEqual(sum(int(r["solved"]) for r in rows), solved)
            self.assertEqual(sum(int(r["calls"]) for r in rows), calls)

    def test_eicrud_missing_commits_are_different_failures(self):
        for v in (107, 112):
            r = self.bird[v, 52]
            self.assertTrue(r["local_loopback"])
            self.assertTrue(r["host_pin_expanded"])
            self.assertTrue(r["dirty"])
            self.assertEqual((r["patch"], r["reward"]), (0, 0))
            self.assertEqual(
                (r["f2p_passed"], r["f2p_total"], r["p2p_passed"], r["p2p_total"]),
                (0, 14, 168, 168),
            )
        earlier, later = self.bird[107, 52], self.bird[112, 52]
        self.assertEqual(earlier["tools"]["invalid_commit"], 2)
        self.assertEqual(earlier["counters"]["stop_invalid_batch"], 1)
        self.assertEqual(later["counters"]["stop_idle"], 1)
        self.assertEqual(later["calls"] - later["last_write_ok"], 140)
        self.assertEqual(later["tree_counts"]["unstaged"], 5)
