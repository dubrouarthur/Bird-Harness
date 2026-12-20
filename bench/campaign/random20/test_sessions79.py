"""Public Qwen local measurements. No network, tokenizer, model or private task data."""

import csv
import io
import unittest
from pathlib import Path

from random20 import phase_stats

HERE = Path(__file__).parent


def data(file):
    with (HERE / file).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class SessionTests(unittest.TestCase):
    def test_public_intervals(self):
        rows = phase_stats.load(HERE / "action-profile.csv")
        body = io.StringIO()
        phase_stats.report(rows, csv.writer(body, lineterminator="\n"))
        self.assertEqual(body.getvalue(), (HERE / "phases79.csv").read_text())
        for verdict, n, late, max_gap in (("pass", 96, 4, 72), ("fail", 69, 3, 77)):
            subset = [r for r in rows if r["verdict"] == verdict]
            before = [phase_stats.gaps(r, ("edit", "suite"))[0] for r in subset]
            self.assertEqual(
                (len(before), sum(g >= 44 for g in before), max(before)),
                (n, late, max_gap),
            )
        self.assertEqual(phase_stats.gaps({"edit": "0"}, ["edit"]), None)
        self.assertEqual(phase_stats.quantiles([]), [""] * 5)

    def test_all_pairs(self):
        rows = data("series79.csv")
        self.assertEqual(len(rows), 24)
        for group, release, total in (
            (rows[:12], "78", 5115573),
            (rows[12:], "79", 3721010),
        ):
            self.assertEqual({r["build"] for r in group}, {"0.1.7.dev" + release})
            self.assertEqual(sum(int(r["tokens"]) for r in group), total)
            self.assertEqual(sum(int(r["calls"]) for r in group), 684)
            self.assertEqual(sum(int(r["executed"]) for r in group), 660)
            self.assertEqual(
                len({(r["kind"], r["step"], r["width"], r["planned"]) for r in group}),
                12,
            )
            for row in group:
                self.assertEqual(row["executed"], row["planned"])
                self.assertEqual(row["outstanding"], "1")
                self.assertRegex(row["visible_sets"], "^[a-f0-9]{64}$")
                self.assertEqual(
                    row["review_requests"],
                    "45 81" if row["planned"] == "90" and release == "79" else "",
                )
        for a, b in zip(rows[:12], rows[12:], strict=True):
            for key in (
                "kind",
                "step",
                "width",
                "planned",
                "executed",
                "lines",
                "calls",
                "last_visible",
                "visible_sets",
            ):
                self.assertEqual(a[key], b[key])
            if int(a["step"]) < int(a["width"]):
                self.assertLess(int(b["tokens"]), int(a["tokens"]))
            else:
                self.assertEqual(
                    int(b["tokens"]) - int(a["tokens"]),
                    188 if b["planned"] == "90" else 0,
                )

    def test_real_git(self):
        rows = data("git79.csv")
        self.assertEqual(len(rows), 4)
        for a, b in zip(rows[:2], rows[2:], strict=True):
            self.assertEqual(a["mode"], b["mode"])
            self.assertEqual((a["reviews"], b["reviews"]), ("0", "2"))
            self.assertLess(int(b["bytes_in"]), int(a["bytes_in"]))
        for row in rows:
            self.assertEqual(row["requests"], "95")
            self.assertEqual(row["outstanding"], "0")
            for key in (
                "commits",
                "failed_before",
                "passed_after",
                "tests_unchanged",
                "clean",
            ):
                self.assertEqual(row[key], "1")

    def test_graph(self):
        from random20 import plot79

        self.assertEqual(plot79.render(), (HERE / "tokens79.svg").read_text())

    def test_context_pressure(self):
        cases = data("pressure79.csv")
        self.assertEqual(len(cases), 10)
        for a, b in zip(cases[:5], cases[5:], strict=True):
            self.assertEqual((a["build"], b["build"]), ("i78", "i79"))
            self.assertEqual(
                {k for k in a if a[k] != b[k]}
                - {"build", "package_py_sha256", "prompt_tokens", "message_bytes"},
                set(),
            )
            for row in (a, b):
                self.assertEqual(row["intact"], row["calls"])
                self.assertEqual(row["system_changed"], "0")
                self.assertEqual(row["unpaired"], "0")
                if row["mode"] == "oversized":
                    self.assertEqual(
                        (row["calls"], row["committed"], row["stop"]),
                        ("0", "0", "budget"),
                    )
                else:
                    self.assertEqual(
                        (row["reads"], row["committed"], row["outstanding"]),
                        ("100", "1", "0"),
                    )
        self.assertEqual(sum(int(row["calls"]) for row in cases[:5]), 447)
        self.assertEqual(sum(int(row["handoff"]) for row in cases[:5]), 15)
