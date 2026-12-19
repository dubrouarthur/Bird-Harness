"""Reproduce the pilot from aggregate receipts, with offline negative controls."""
import unittest
from decimal import Decimal as D

from round35 import report as f


def fixture():
    rows = []
    for slot, _, task, attempt in f.compare.allocation():
        if task not in f.LIMITS:
            continue
        for arm, revision in f.REVISIONS.items():
            row = dict.fromkeys(f.FIELDS, "")
            row.update(slot=str(slot), panel="terminal", task=task, attempt=str(attempt),
                       arm=arm, candidate=revision, snapshot_sha256="b"*64,
                       verdict="pass", archived_verdict="pass", stop="answer", delivered="True",
                       calls="2", prompt_tokens="10000", output_tokens="5000", seconds="50",
                       seconds_limit=str(f.LIMITS[task]), reduced_calls="0", usd_with_reserves="0.001715000",
                       reserve_usd="0", proposed_reads="3", proposed_bounded_reads="1",
                       proposed_commands="5", proposed_writes="2")
            rows.append(row)
    return rows


class PilotTests(unittest.TestCase):
    def test_complete_reproducible(self):
        rows = fixture()
        rows[0].update(verdict="fail", archived_verdict="fail")
        page = f.report(rows)
        self.assertEqual(page, f.report(rows[::-1]))
        self.assertIn("11/12 pour la stable et 12/12 pour la candidate (+8,3 points)", page)
        self.assertIn("cancel-async-tasks` | 2/3 | 3/3 | +1", page)
        self.assertIn("cancel-async-tasks` | 1 | × → ✓", page)
        self.assertIn("Stable | Position | Candidate | Position", page)
        self.assertIn("Indice simulé 70/30", page)
        self.assertIn("0,041160000 USD", page)
        self.assertIn("12/36", page)
        self.assertIn("Aucun classement officiel", page)
        self.assertEqual(f.compare.sensitivity(rows)[0], 24*5000)

    def test_exact_paired_inversions(self):
        self.assertEqual(f.uncertainty([0, 0, 0, 0]), (0, 0, 16))
        self.assertEqual(f.uncertainty([3, 3, 3, 3]), (100, 100, 2))
        self.assertEqual(f.uncertainty([-3, -3, -3, -3]), (-100, -100, 2))
        self.assertEqual(f.uncertainty([1, 0, 0, 0]), (0, D(100)/9, 16))
        self.assertEqual(f.uncertainty([-1, 1, 0, 0]), (-D(100)/9, D(100)/9, 16))
        with self.assertRaises(ValueError):
            f.uncertainty([1]*12)

    def test_no_missing_or_duplicate_pair(self):
        rows = fixture()
        for bad in (rows[:-1], rows+[rows[0]], [rows[1], *rows[1:]], rows[2:] + rows[:2]*2,
                    rows[:-2]+rows[:2]):
            with self.assertRaises(ValueError):
                f.report(bad)

    def test_pins_and_counts(self):
        for key, value in (("slot", "9"), ("attempt", "2"), ("panel", "repository-local"),
                           ("task", "regex-log"), ("candidate", "0"*40), ("arm", "candidate"),
                           ("seconds_limit", "1200"), ("seconds", "900.001"), ("stop", "local_deadline"),
                           ("reduced_calls", "1"), ("proposed_reads", "-1"), ("proposed_bounded_reads", "4"),
                           ("snapshot_sha256", ""), ("stop", "budget"), ("verdict", "infra"),
                           ("archived_verdict", "fail"), ("calls", "0"), ("reserve_usd", "0.001"),
                           ("usd_with_reserves", "0.001715001"), ("output_tokens", "NaN"),
                           ("proposed_commands", "0.1"), ("extra", "")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                rows = fixture()
                rows[0][key] = value
                f.report(rows)

    def test_deadline_and_zero_passes(self):
        rows = fixture()
        rows[0].update(stop="local_deadline", seconds="900", archived_verdict="fail")
        for r in rows[1::2]:
            r.update(verdict="fail", archived_verdict="fail")
        page = f.report(rows)
        self.assertIn("12/12 pour la stable et 0/12 pour la candidate", page)
        self.assertIn("Candidate | 0,020580000 | 0,001715 | — |", page)

    def test_published_page(self):
        path = f.HERE / "trials.csv"
        if not path.exists():
            self.skipTest("Awaiting closed paired export")
        self.assertEqual(f.report(f.read(path)), (f.HERE/"report.md").read_text(encoding="utf-8"))


class ChartTests(unittest.TestCase):
    def test_complete_comparison_only(self):
        rows = fixture()
        self.assertIn("Bird stable", f.chart(rows))
        with self.assertRaises(ValueError):
            f.chart(rows[1:])

    def test_published_chart(self):
        path = f.HERE / "trials.csv"
        if not path.exists():
            self.skipTest("No public export yet")
        with path.open(encoding="utf-8", newline="") as stream:
            svg = f.chart(list(f.csv.DictReader(stream)))
        self.assertEqual(svg, (f.HERE / "paired.svg").read_text(encoding="utf-8"))
