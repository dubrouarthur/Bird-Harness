import csv
import hashlib
import io
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from . import summary as s


def example_rows():
    """Construct throwaway controls from the verified H117 rows, never a trial file."""
    baseline = s.previous.frozen()
    return [
        {**baseline["git8", task, "117", 1], "arm": arm}
        for task in s.TASKS
        for arm in s.NEW
    ]


class MatchedGit(unittest.TestCase):
    def test_identity_fixture_and_census(self):
        rows = example_rows()
        self.assertEqual(len(s.verify(rows)), 40)
        for bad in (rows[:-1], [*rows, rows[0]]):
            with self.assertRaises(ValueError):
                s.verify(bad)
        for key, value in (
            ("panel", "git4"),
            ("arm", "117"),
            ("task", "unknown"),
            ("attempt", "2"),
            ("fixture_sha", rows[-1]["fixture_sha"]),
            ("route", "check unknown"),
            ("calls_metered", "33"),
            ("output_tokens", "0"),
            ("length_finishes", "40"),
            ("repair_second", "2"),
            ("repair_total", "-1"),
            ("unrecognized", "extra"),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                s.verify([{**rows[0], key: value}, *rows[1:]])
        rows[0]["route"] = "slice check review reproduce"
        s.verify(rows)

    def test_success_requires_the_independent_commit_grade(self):
        rows = example_rows()
        accepted = next(row for row in rows if row["verdict"] == "pass")
        for key, value in (
            *((k, "0") for k in s.previous.GIT),
            ("stop", "interrupted"),
            ("verdict", "ungraded"),
            ("verdict", "fail"),
            ("verdict", "unknown"),
            ("committed_ok", ""),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                s.verify([{**r, key: value} if r is accepted else r for r in rows])
        rejected = next(row for row in rows if row["verdict"] == "fail")
        rejected["verdict"] = "pass"
        with self.assertRaises(ValueError):
            s.verify(rows)

    def test_interruption_removes_the_same_task_and_cost_for_every_arm(self):
        rows = example_rows()
        interrupted = rows[0]
        interrupted.update({k: "" for k in s.previous.GIT})
        interrupted.update(verdict="ungraded", stop="interrupted", outstanding="")
        data = s.verify(rows)
        matched = s.compare(data)
        self.assertEqual(len(s.compare(data, ("117", "158"))["117"]), 8)
        for arm, items in matched.items():
            self.assertEqual([r["task"] for r in items], list(s.TASKS[1:]))
            self.assertEqual(
                s.totals(items)[2:],
                s.metrics([data["git8", t, arm, 1] for t in s.TASKS[1:]]),
            )
        with self.assertRaises(ValueError):
            s.totals([interrupted])
        for bad in ((), ("157", "157"), ("unknown",)):
            with self.assertRaises(ValueError):
                s.compare(data, bad)

    def test_no_shared_verdict_cannot_be_scored_zero(self):
        rows = example_rows()
        for r in rows:
            if r["arm"] == "157":
                r.update({k: "" for k in s.previous.GIT})
                r.update(verdict="ungraded", stop="interrupted", outstanding="")
        data = s.verify(rows)
        self.assertFalse(any(s.compare(data).values()))
        self.assertIn("Comparaison indisponible", s.chart(data))
        with patch.object(s, "frozen", return_value=data):
            self.assertIn("No shared verdicts", s.brief(True))
            self.assertIn("Aucun verdict commun", s.brief(False))

    def test_graph_and_readme_show_the_same_totals(self):
        data = s.verify(example_rows())
        self.check_outputs(data)

    def check_outputs(self, data):
        with patch.object(s, "frozen", return_value=data):
            english, french = s.brief(True), s.brief(False)
        self.assertIn("Outside Harness Hub", english)
        self.assertIn("Hors Harness Hub", french)
        svg = s.chart(data)
        ElementTree.fromstring(svg)
        for h, rows in s.compare(data).items():
            if not rows:
                continue
            won, n, calls, usd = s.totals(rows)
            for output in (english, french):
                self.assertIn(s.URL, output)
                self.assertIn(f"{s.LABELS[h]} {won}/{n} ({calls})", output)
            for item in (
                s.LABELS[h],
                f"{won}/{n}",
                calls,
                f"{usd:.5f}".replace(".", ","),
            ):
                self.assertIn(f">{item}<", svg)

    def test_csv_contract_in_memory(self):
        rows = example_rows()
        tmp = io.StringIO()
        writer = csv.DictWriter(tmp, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
        raw = tmp.getvalue().encode()
        with (
            patch.object(s, "BASE") as base,
            patch.object(s, "SHA", hashlib.sha256(raw).hexdigest()),
        ):
            receipt = base.__truediv__.return_value.read_bytes
            receipt.return_value = raw
            self.assertEqual(s.frozen(), s.verify(rows))
            receipt.return_value = raw + b"\n"
            with self.assertRaisesRegex(ValueError, "digest"):
                s.frozen()
            duplicate = raw.replace(b"arm,", b"arm,arm,", 1)
            receipt.return_value = duplicate
            with patch.object(s, "SHA", hashlib.sha256(duplicate).hexdigest()):
                with self.assertRaisesRegex(ValueError, "header"):
                    s.frozen()

    def test_pinned_receipts(self):
        data = s.frozen()
        self.assertEqual(len(data), 40)
        self.check_outputs(data)
        with patch.object(s, "SHA", "0" * 64), self.assertRaises(ValueError):
            s.frozen()
