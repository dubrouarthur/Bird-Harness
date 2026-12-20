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

    def test_delivery52_frozen_diagnostic_and_latest_public_coverage(self):
        slots = {r["slot"]:r for r in read("trials52.csv") if r["benchmark"] == "deep-swe" and r["status"] in ("pass", "fail")}
        checks = {r["slot"]:r for r in read("checks52.csv")}
        rows = read("delivery52.csv")
        self.assertEqual(len(slots), len(rows))
        self.assertEqual(set(slots), {r["slot"] for r in rows})
        for row in rows:
            self.assertEqual(row["patch_bytes"], checks[row["slot"]]["patch_bytes"])
            self.assertIn(row["git_last"], ("dirty", "clean", "unknown", ""))
        sample = {3,4,7,9,10,12,14,15,17,18,19,23,24,27,29,35}
        empty = [r for r in rows if int(r["slot"]) in sample and r["patch_bytes"] == "0"]
        self.assertEqual(len(empty),14)
        self.assertEqual(sum(int(r["accepted_edits"]) > 0 for r in empty),13)
        self.assertEqual(sum(r["git_last"] == "dirty" for r in empty),12)
        self.assertEqual(sum(r["detail"] == "idle" for r in empty),12)
        self.assertEqual(sum(int(r["commands"]) for r in empty),664)
        self.assertEqual(sum(int(r["refused"]) for r in empty),231)

    def test_history_diagnostics_align_with_grades(self):
        slots = {r["slot"]:r["benchmark"] for r in read("trials52.csv") if r["status"] in ("pass", "fail")}
        rows = read("history52.csv")
        self.assertEqual(len(slots),len(rows))
        self.assertEqual(slots,{r["slot"]:r["benchmark"] for r in rows})
        for row in rows:
            for name in ("missing_edits", "missing_content", "extra_read_fields", "diagnostic_error"):
                self.assertTrue(row[name].isdigit())
            self.assertTrue(row["microcompactions"] == "" or row["microcompactions"].isdigit())

    def test_partial_rank_bounds_ties_and_no_unscored_penalty(self):
        from decimal import Decimal as D
        from random20.results import remaining_ranks
        row = dict(target=2, wins=1, graded=4)
        control = {"a":D("0.5"), "b":D("0.5"), "c":D("0.2"), "d":D("0.1")}
        self.assertEqual(remaining_ranks({"repo":row}, "repo", {"repo":control}), (1,4))
        self.assertEqual(remaining_ranks({"repo":dict(row,graded=6)}, "repo", {"repo":control}), (4,4))
        with self.assertRaises(ValueError):
            remaining_ranks({"repo":dict(row,graded=7)}, "repo", {"repo":control})
        self.assertEqual(row,dict(target=2, wins=1, graded=4))

    def test_partial_macro_rank_has_equal_suite_weight(self):
        from decimal import Decimal as D
        from random20.results import remaining_ranks
        summary = {"terminal":dict(target=1,wins=3,graded=3), "repo":dict(target=3,wins=0,graded=8)}
        controls = {"overall":{"a":D("0.5"),"b":D("0.55"),"c":D("0.67")}}
        self.assertEqual(remaining_ranks(summary, "overall", controls),(2,3))

    def test_diagnostic_pilots_never_replace_a_graded_task(self):
        allowed = {"3","4","7","10","12","18"}
        evidence = {r["slot"]:r for r in read("checks52.csv")}
        seen = set()
        for row in read("pilot-comparison.csv"):
            key = row["series"],row["slot"]
            self.assertNotIn(key,seen)
            seen.add(key)
            self.assertIn(row["slot"],allowed)
            self.assertIn(row["series"],("52","53","57"))
            if row["series"]=="52":
                self.assertEqual(row["patch_bytes"],evidence[row["slot"]]["patch_bytes"])
                self.assertEqual(row["new_pass"],evidence[row["slot"]]["passed"])
            status = row["new_pass"]==row["new_total"] and row["old_pass"]==row["old_total"] and int(row["patch_bytes"])>0
            self.assertEqual(row["status"]=="pass",status)
        self.assertEqual({s for v,s in seen if v=="52"},allowed)
