"""Offline checks for two disjoint waves. Synthetic examples are never written to disk."""
import unittest
from decimal import Decimal as D
from unittest.mock import Mock, patch
from xml.etree import ElementTree

from round35 import expanded as f
from round35.test_report import fixture


def extra():
    rows = []
    template = fixture()[0]
    for slot, _, task, attempt in f.compare.allocation():
        if task in f.SECOND:
            for arm, revision in f.pilot.REVISIONS.items():
                rows.append(dict(template, slot=str(slot), task=task, attempt=str(attempt),
                                 arm=arm, candidate=revision, seconds_limit="900"))
    return rows


class ExpandedTests(unittest.TestCase):
    def test_independent_waves_and_joint_reference(self):
        first, second = fixture(), extra()
        first[0].update(verdict="fail", archived_verdict="fail")
        second[1].update(verdict="fail", archived_verdict="fail")
        second[3].update(verdict="fail", archived_verdict="fail")
        arms = f.validate(first, second)
        self.assertEqual(list(map(len, arms)), [24, 24])
        self.assertEqual([f.prior.wins(arm) for arm in arms], [23, 22])
        self.assertEqual({r["task"] for r in arms[1]}, set(f.ALL))
        page = f.report(first, second)
        self.assertIn("Pilote | 11/12 → 12/12 | +8,3", page)
        self.assertIn("Extension | 12/12 → 10/12 | -16,7", page)
        self.assertIn("Ensemble | 23/24 → 22/24 | -4,2", page)
        self.assertIn("0,082320000 USD", page)
        self.assertEqual(page.count("Indice simulé 70/30"), 3)
        self.assertEqual(page.count("Réussites sur 24"), 1)
        self.assertEqual(page.count("Réussites sur 12"), 2)
        self.assertIn("Aucun rang officiel", page)
        self.assertEqual(page, f.report(first[::-1], second[::-1]))

    def test_task_signs_not_attempt_signs(self):
        self.assertEqual(f.sensitivity([0]*8), (0, 0, 256, 256))
        self.assertEqual(f.sensitivity([3]*8), (100, 100, 2, 256))
        self.assertEqual(f.sensitivity([-3]*8), (-100, -100, 2, 256))
        self.assertEqual(f.sensitivity([1]+[0]*7), (0, D(100)/21, 256, 256))
        self.assertEqual(f.sensitivity([0, 1, 0, 1]), (D(100)/9, D(200)/9, 8, 16))
        for bad in ([2]*24, [4]*8, [], [True]*8):
            with self.assertRaises(ValueError):
                f.sensitivity(bad)

    def test_missing_duplicate_and_wrong_waves(self):
        a, b = fixture(), extra()
        for x, y in ((a[1:], b), (a, b[:-1]), (a, b + b[:1]), (a, a), (b, a),
                     (a, [*b[1:], b[1]]), (a, [*b[:-2], *b[:2]]), (a, [*b[:-1], a[0]])):
            with self.assertRaises(ValueError):
                f.validate(x, y)

    def test_unscored_wrong_revision_or_bad_meter(self):
        a, b = fixture(), extra()
        for field, value in (("slot", "7"), ("arm", "reference"), ("candidate", "0"*40),
                             ("seconds", "0"), ("seconds", "900.01"), ("seconds_limit", "1800"),
                             ("panel", "repository-local"), ("attempt", "2"), ("stop", "local_deadline"),
                             ("stop", "budget"), ("verdict", "infra"), ("archived_verdict", "fail"),
                             ("snapshot_sha256", ""), ("delivered", ""), ("reduced_calls", "1"),
                             ("reserve_usd", "0.001"), ("calls", "0"), ("prompt_tokens", "NaN"),
                             ("usd_with_reserves", "0.001715001"), ("proposed_bounded_reads", "4"),
                             ("proposed_commands", "-1"), ("extra", "")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                f.validate(a, [b[0], dict(b[1], **{field: value}), *b[2:]])

    def test_zero_candidate_passes_and_verified_deadline(self):
        first, second = fixture(), extra()
        second[0].update(archived_verdict="fail", stop="local_deadline", seconds="900")
        for r in first[1::2] + second[1::2]:
            r.update(verdict="fail", archived_verdict="fail")
        page = f.report(first, second)
        self.assertIn("Ensemble | 24/24 → 0/24", page)
        self.assertIn("Bird 35 | 0,041160000 | 0,001715 | — |", page)

    def test_uninvoiced_reference_preserves_performance_and_suppresses_all_price_ranks(self):
        first, second = fixture(), extra()
        row = next(r for r in second if (r["task"], r["arm"], r["attempt"]) == ("raman-fitting", "reference", "1"))
        row.update(stop="local_deadline", seconds="900", archived_verdict="fail", verdict="fail")
        settled = f.report(first, second)
        svg = f.chart(first, second)
        row.update(reserve_usd="0.170000000", usd_with_reserves="0.171715000")
        page = f.report(first, second)
        self.assertIn("0,082320000 USD hors réserves", page)
        self.assertIn("0,170000000 USD de réserves", page)
        self.assertIn("engagement maximal de **0,252320000 USD", page)
        self.assertIn("Stable · `raman-fitting` · essai 1 · 0,170000000 USD en réserve", page)
        self.assertIn("Ensemble | Stable | 0,041160000 | 0,170000000 | 0,211160000 | 48 |", page)
        self.assertIn("Ensemble | 23/24 → 24/24", page)
        for text in ("70/30", "USD simulés", "USD/essai", "USD/réussite", "soldé", "réglé"):
            self.assertNotIn(text, page)
        for metric in ("Réussites sur ", "Tâches à 3/3", "Appels/essai", "Secondes/essai"):
            def lines(doc):
                return [line for line in doc.splitlines() if line.startswith("| " + metric)]
            self.assertEqual(len(lines(page)), 3)
            self.assertEqual(lines(page), lines(settled))
        self.assertEqual(svg, f.chart(first, second))
        self.assertEqual(page, f.report(first[::-1], second[::-1]))

    def test_reserves_on_both_arms_include_unbilled_only_call(self):
        first, second = fixture(), extra()
        for row in second[:2]:
            row.update(stop="local_deadline", seconds="900.000", archived_verdict="fail",
                       reserve_usd="0.17", usd_with_reserves="0.17", prompt_tokens="0", output_tokens="0", calls="1")
        page = f.report(first, second)
        self.assertEqual(page.count("USD en réserve à l’échéance"), 2)
        self.assertIn("0,340000000 USD de réserves", page)
        self.assertIn("0,078890000 USD hors réserves", page)
        self.assertIn("0,418890000 USD", page)
        self.assertIn("Ensemble | 24/24 → 24/24", page)
        self.assertNotIn("70/30", page)
        self.assertNotIn("USD simulés", page)

    def test_reservations_cannot_hide_invalid_receipts(self):
        first, second = fixture(), extra()
        second[0].update(stop="local_deadline", seconds="900", archived_verdict="fail",
                         reserve_usd="0.17", usd_with_reserves="0.171715")
        for field, value in (("seconds","899.99"), ("stop","answer"), ("reserve_usd","0.18"),
                             ("reserve_usd","-1"), ("reserve_usd","0.0000000001"),
                             ("reserve_usd","NaN"), ("archived_verdict","pass"), ("calls","0")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                f.validate(first, [dict(second[0], **{field:value}), *second[1:]])
        for i in (1, 2):
            rows = second.copy()
            rows[i] = dict(rows[i], usd_with_reserves="0.001715001")
            with self.subTest(index=i), self.assertRaises(ValueError):
                f.validate(first, rows)

    def test_svg(self):
        a, b = fixture(), extra()
        svg = f.chart(a, b)
        self.assertEqual(ElementTree.fromstring(svg).attrib["role"], "img")
        for label in [*f.ALL, "Pilote", "Extension", "24/24", "48 → 48"]:
            self.assertIn(label, svg)
        with self.assertRaises(ValueError):
            f.chart(a, b[1:])

    def test_check_is_read_only_and_detects_stale_file(self):
        a, b = fixture(), extra()
        files = {name: Mock() for name in ("trials.csv", "stage2.csv", "expanded.svg", "expanded.md")}
        files["expanded.svg"].read_bytes.return_value = f.chart(a, b).encode()
        files["expanded.md"].read_bytes.return_value = f.report(a, b).encode()
        with patch("sys.argv", ["expanded", "--check"]), patch.object(f, "HERE") as here, \
                patch.object(f, "read", side_effect=[a, b, a, b]):
            here.__truediv__.side_effect = files.__getitem__
            f.main()
            files["expanded.svg"].read_bytes.return_value = b"stale"
            with self.assertRaises(SystemExit):
                f.main()
        for path in files.values():
            path.write_bytes.assert_not_called()

    def test_released_artifacts(self):
        if not (f.HERE / "stage2.csv").exists():
            self.skipTest("Awaiting complete second wave")
        with patch("sys.argv", ["expanded", "--check"]):
            f.main()
