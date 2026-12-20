"""Reconcile diagnostics without counting any as a leaderboard trial."""
import csv
from collections import Counter
from decimal import Decimal
from pathlib import Path
import unittest


def rows(name):
    with (Path(__file__).parent / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class DeliveryEvidence(unittest.TestCase):
    def test_controls(self):
        data = [r for r in rows("qa-comparison.csv") if r["series"] == "72"]
        self.assertEqual([(r["slot"], r["task"]) for r in data],
                         [("1", "range"), ("2", "order"), ("3", "money")])
        self.assertTrue(all(r["status"] == "pass" and r["delivered"] == r["verified"] == "1"
                            for r in data))
        self.assertEqual(sum(int(r["calls"]) for r in data), 42)
        self.assertEqual(sum(Decimal(r["seconds"]) for r in data), Decimal("140.157"))
        self.assertEqual(sum(Decimal(r["inference_usd"]) for r in data), Decimal("0.005152884"))

    def test_matched_sessions(self):
        data = rows("sessions73.csv")
        panel = [(k, r, c) for k, runners, cases in (
            ("session", ("jest", "vitest", "npm", "cargo", "pytest"), ("green", "red", "incomplete")),
            ("worker", ("npm", "pytest"), ("green", "red")),
            ("session", ("restored",), ("test_called",)),
        ) for r in runners for c in cases]
        self.assertEqual(Counter((r["series"], r["kind"], r["runner"], r["case"]) for r in data),
                         Counter((v, *case) for v in ("72", "73") for case in panel))
        for row in data:
            improved = row["series"] == "73" and row["case"] in {"green", "test_called"}
            self.assertEqual(int(row["observed"]), int(improved))
            if row["case"] == "green":
                self.assertEqual(int(row["requests"]), 2 if improved else 3)

    def test_same_reference_attempts(self):
        data = rows("deep-swe-matched.csv")
        self.assertEqual(len(data), 7)
        self.assertTrue(all(r["scope"] == "slots_10_12_18_attempt_1" and r["scored"] == "3" for r in data))
        self.assertEqual({r["harness"]: (int(r["passed"]), int(r["calls_total"])) for r in data}, {
            "bird-52": (0, 120), "bird-57": (0, 1856), "openhands-sdk": (3, 308),
            "deepseek-harness": (2, 283), "claude-code": (2, 326),
            "mini-swe-agent": (2, 246), "oppi": (2, 243),
        })
        full = {r["harness"]: r for r in rows("deep-swe-scopes.csv")}
        for r in data:
            same = full[r["harness"]]
            self.assertEqual(same["source_sha256"], r["source_sha256"])
            if not r["harness"].startswith("bird-"):
                self.assertEqual(same["scored"], "324")
                self.assertFalse(r["bird_local_s_mean"])
            else:
                self.assertFalse(r["hlb_agent_s_mean"])
