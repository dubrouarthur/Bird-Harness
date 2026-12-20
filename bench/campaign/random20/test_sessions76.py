"""Public aggregates, coverage and bench invariants. No network or provider."""

import csv
import statistics
import unittest
from pathlib import Path

HERE = Path(__file__).parent


def read(name):
    with (HERE / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class SessionPanel(unittest.TestCase):
    def test_exact_schedule_and_metadata(self):
        plan = {
            (r["task"], r["attempt"])
            for r in read("schedule.csv")
            if r["benchmark"] == "deep-swe"
        }
        self.assertEqual(len(plan), 33)
        expected = {
            "deepseek-harness": (24, 125, 32, 3, 33, 32),
            "openhands-sdk": (23, 132, 32, 11, 29, 23),
            "claude-code": (18, 104, 0, 0, 33, 32),
            "mini-swe-agent": (16, 78, 0, 0, 31, 31),
            "oppi": (15, 90, 0, 0, 31, 31),
        }
        rows = read("action-profile.csv")
        self.assertEqual(len(rows), len(plan) * len(expected))
        self.assertEqual(len({r["file_sha256"] for r in rows}), len(rows))
        for name, stats in expected.items():
            block = [r for r in rows if r["harness"] == name]
            self.assertEqual({(r["task"], r["attempt"]) for r in block}, plan)
            present = (
                sum(r["verdict"] == "pass" for r in block),
                statistics.median(int(r["calls"]) for r in block),
                *(
                    sum(int(r[field]) > 0 for r in block)
                    for field in ("plan", "plan_early", "batches", "view_groups")
                ),
            )
            self.assertEqual(present, stats)
        for r in rows:
            self.assertEqual(r["status"], "ok")
            self.assertIn(r["verdict"], {"pass", "fail"})
            self.assertRegex(r["file_sha256"], r"^[a-f0-9]{64}$")
            self.assertLessEqual(int(r["batches"]), int(r["turns"]))
            self.assertLessEqual(
                int(r["view_groups"]) + int(r["mixed_groups"]), int(r["batches"])
            )
            for field in set(r) - {
                "harness",
                "task",
                "status",
                "verdict",
                "file_sha256",
            }:
                self.assertTrue(r[field].isdecimal())
        self.assertEqual(sum(int(r["view_groups"]) for r in rows), 1409)
        self.assertEqual(sum(int(r["batches"]) for r in rows), 2567)
        groups = read("groups77.csv")
        for a, b in zip(rows, groups, strict=True):
            for k in ("harness", "task", "attempt"):
                self.assertEqual(a[k], b[k])
        for k, total in (
            ("with_git_review", 100),
            ("just_git_review", 2),
            ("with_stage_or_commit", 3),
            ("review_view", 92),
            ("suite_in_group", 73),
        ):
            self.assertEqual(sum(int(r[k]) > 0 for r in groups), total)

    def test_git_replay(self):
        cases = read("git76.csv")
        self.assertEqual([int(r["calls"]) for r in cases], [21, 21, 13, 15])
        self.assertEqual([int(r["tools"]) for r in cases], [19, 19, 19, 21])
        self.assertEqual([int(r["reminder"]) for r in cases], [0, 1, 1, 1])
        for r in cases:
            self.assertEqual(r["reads"], "12")
            for k in (
                "failed_before",
                "passed_after",
                "tests_unchanged",
                "commits",
                "clean",
            ):
                self.assertEqual(r[k], "1")
        self.assertGreater(int(cases[1]["wire_bytes"]), int(cases[0]["wire_bytes"]))

    def test_sliding_and_duplicate_windows(self):
        data = read("sessions75.csv")
        self.assertEqual(len(data), 33)
        for version in (73, 74, 75):
            cases = {
                r["scenario"]: r for r in data if r["version"] == f"0.1.7.dev{version}"
            }
            self.assertEqual(len(cases), 11)
            for name in ("head", "tail"):
                self.assertEqual(
                    int(cases[name + "-nested"]["calls"]), 98 if version == 73 else 10
                )
                self.assertEqual(
                    int(cases[name + "-numeric"]["shell"]), 9 if version == 73 else 96
                )
                self.assertEqual(int(cases[name + "-sliding"]["shell"]), 96)
            self.assertEqual(
                [int(cases[t]["demo_reads"]) for t in ("xml", "python", "json")],
                [int(version == 73)] * 3,
            )
            self.assertEqual(cases["structured"]["requested_reads"], "1")


class LargerPanel(unittest.TestCase):
    def test_matched_comparison(self):
        rows = read("turns77.csv")
        keys = ("harness", "task", "attempt")

        def key(r):
            return tuple(r[k] for k in keys)

        match = {key(r): r for r in rows}
        self.assertEqual(len(match), len(rows))
        self.assertEqual(len(rows), 264)
        for r in read("action-profile.csv"):
            for name in ("file_sha256", "verdict", "calls"):
                self.assertEqual(r[name], match[key(r)][name])
            self.assertEqual(r["turns"], match[key(r)]["tool_turns"])
        scores = {
            "deepseek-harness": (24, 125, 216),
            "openhands-sdk": (23, 132, 364),
            "grok-build": (20, 146, 287),
            "zcode": (19, 128, 230),
            "qwen-code": (18, 82, 188),
            "claude-code": (18, 104, 192),
            "mini-swe-agent": (16, 78, 188),
            "oppi": (15, 90, 282),
        }
        plan = {
            (r["task"], r["attempt"])
            for r in read("schedule.csv")
            if r["benchmark"] == "deep-swe"
        }
        for name, expected in scores.items():
            group = [r for r in rows if r["harness"] == name]
            self.assertEqual({(r["task"], r["attempt"]) for r in group}, plan)
            calls = [int(r["calls"]) for r in group]
            self.assertEqual(
                (
                    sum(r["verdict"] == "pass" for r in group),
                    statistics.median(calls),
                    max(calls),
                ),
                expected,
            )
        self.assertEqual(sum(int(r["triple"]) > 0 for r in rows), 4)
        self.assertEqual(sum(int(r["most_common"]) >= 6 for r in rows), 1)
        self.assertEqual(sum(int(r["alternating"]) > 0 for r in rows), 0)

    def test_issue_ref_and_request_groups(self):
        rows = read("git77.csv")
        self.assertEqual(len(rows), 9)
        for r in rows:
            new = r["version"] == "0.1.7.dev77"
            self.assertEqual(r["version_matches"], str(int(new)))
            expected = int(new or r["scenario"] != "issue-8")
            self.assertEqual(r["commits"], str(expected))
            self.assertEqual(r["clean"], str(expected))
            self.assertEqual(
                int(r["groups"]), 4 + int(r["scenario"] == "grouped") if new else 0
            )
            for k in ("tests_unchanged", "failed_before", "passed_after"):
                self.assertEqual(int(r[k]), 1)
        self.assertEqual(rows[-1]["requests"], "14")


class FilteredSearch(unittest.TestCase):
    def test_sliding_and_duplicate_receipts(self):
        rows = read("replay78.csv")
        self.assertEqual(len(rows), 18)
        for before, after in zip(rows[:9], rows[9:], strict=True):
            for field in (
                "scenario",
                "proposals",
                "distinct_outputs",
                "recover",
                "writes",
            ):
                self.assertEqual(before[field], after[field])
            self.assertEqual(
                (before["version"], after["version"]), ("0.1.7.dev77", "0.1.7.dev78")
            )
            if after["scenario"].endswith("-sliding"):
                self.assertEqual((after["runs"], after["notice_at"]), ("120", "0"))
            else:
                self.assertEqual(
                    (after["calls"], after["notice_at"], after["stop"]),
                    ("10", "4", "no_progress"),
                )
        self.assertEqual(
            [r["calls"] for r in rows if r["scenario"] == "mix"], ["123", "10"]
        )

    def test_responding_to_notice_is_necessary(self):
        rows = read("real78.csv")
        self.assertEqual([int(r["commits"]) for r in rows], [0, 0, 0, 1])
        self.assertEqual([int(r["requests"]) for r in rows], [123, 123, 10, 12])
        self.assertEqual(rows[-1]["respond_to_notice"], "1")
        self.assertEqual(rows[-1]["notice_at"], "4")
        for r in rows:
            self.assertEqual((r["clean"], r["tests_unchanged"]), ("1", "1"))
            self.assertEqual(
                (r["failed_before"], r["passed_after"]), (r["commits"], r["commits"])
            )
