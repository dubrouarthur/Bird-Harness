"""Audit controls and pilots must never count as additional scored slots."""
import csv
import unittest
from pathlib import Path

HERE = Path(__file__).parent


def read(name):
    with (HERE/name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Diagnostics(unittest.TestCase):
    def test_delivery_on_all_eleven_images(self):
        plan = {r["slot"]: r["task"] for r in read("schedule.csv")
                if r["benchmark"] == "deep-swe" and r["attempt"] == "1"}
        rows = read("git-delivery.csv")
        self.assertEqual(len(rows), len(plan))
        self.assertEqual({r["slot"]:r["task"] for r in rows}, plan)
        for r in rows:
            self.assertTrue(all(r[k] == "0" for k in ["identity_before","commit_before"]))
            self.assertTrue(all(r[k] == "1" for k in ["staged","initial_clean","git_c_control","commit_after",
                                                      "collected_after","clean_after","config_intact"]))

    def test_separate_pilots(self):
        plan = {r["slot"]: r["task"] for r in read("schedule.csv")}
        official_draw = {r["series"] for r in read("versions.csv")}
        seen = set()
        for row in read("pilots.csv"):
            self.assertNotIn(row["series"], official_draw)
            key = row["series"], row["slot"]
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertEqual(row["task"], plan[row["slot"]])
            self.assertIn(row["status"], ("pass", "fail", "infra"))
            if row["status"] == "infra":
                self.assertEqual(row["passed"], "")
                continue
            self.assertGreater(int(row["total"]), 0)
            done = row["passed"] == row["total"] and row["preserved"] == row["previous"]
            self.assertEqual(row["status"] == "pass", done)
            if done and row["patch_bytes"]:
                self.assertGreater(int(row["patch_bytes"]), 0)

    def test_scored_delivery_counters(self):
        trials = {r["slot"]: r for r in read("trials35.csv")
                  if r["benchmark"] == "deep-swe" and r["status"] in {"pass","fail"}}
        checks = {r["slot"]:r for r in read("checks35.csv")}
        rows = read("delivery35.csv")
        self.assertEqual(len(rows), len(trials))
        self.assertEqual({r["slot"] for r in rows}, set(trials))
        for row in rows:
            check = checks[row["slot"]]
            self.assertEqual(row["patch_bytes"], check["patch_bytes"])
            self.assertEqual(row["stop"], check["stop"])
            self.assertIn(row["detail"], ("","idle","replays","flip","same_check"))
            self.assertIn(row["last_two_schema_errors"], ("","0","1"))
            for k in ("runs","runs_refused","gates","writes","malformed_calls","compactions"):
                self.assertTrue(row[k] == "" or row[k].isdigit())

    def test_isolated_git_on_same_images(self):
        original = {r["slot"]:r["task"] for r in read("git-delivery.csv")}
        rows = read("git-isolated50.csv")
        self.assertEqual(len(rows), len(original))
        self.assertEqual({r["slot"]:r["task"] for r in rows}, original)
        for row in rows:
            self.assertTrue(all(row[k] == "1" for k in ("identity","commit","collected","clean","config_intact")))
