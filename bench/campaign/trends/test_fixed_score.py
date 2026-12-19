"""Offline regression and rejection cases for the fixed 70/30 series."""
import unittest
from decimal import Decimal as D, localcontext
from unittest.mock import patch

from trends import fixed_score as f


class FixedScoreTests(unittest.TestCase):
    def test_published_receipts_and_unrounded_ranks(self):
        expected = [
            ("26", 7, None, "", "0.082036950"),
            ("27", 7, None, "", "0.072408010"),
            ("32", 8, "69.32", "21/26", "0.149748292"),
            ("33", 8, "82.09", "8/26", "0.063222324"),
            ("34", 7, "64.64", "24/26", "0.099042108"),
            ("35-ref", 6, "58.37", "26/26", "0.108489580"),
            ("35", 7, "75.16", "17/26", "0.059999628"),
        ]
        actual = f.rows()
        self.assertEqual(len(actual), len(expected))
        for point, (label, wins, score, rank, usd) in zip(actual, expected, strict=True):
            with self.subTest(label=label):
                self.assertEqual(set(point), {"label", "wins", "score", "rank", "usd"})
                self.assertEqual((point["label"], point["wins"], point["rank"], point["usd"]),
                                 (label, wins, rank, D(usd)))
                if score is None:
                    self.assertIsNone(point["score"])
                else:
                    self.assertIsInstance(point["score"], D)
                    self.assertEqual(point["score"].quantize(D("0.01")), D(score))
        # Unrelated rendering precision cannot change a close rank.
        with localcontext() as ctx:
            ctx.prec = 4
            self.assertEqual(actual, f.rows())

    def test_rank_uses_exact_ties(self):
        values = [D("92"), D("86.511"), D("86.511")] + [D("50")] * 22
        self.assertEqual(f._rank(D("86.511"), values), "=2/26")
        self.assertEqual(f._rank(D("86.510"), values), "4/26")

    def test_only_exact_nine_attempts(self):
        trials = [r for r in f._read("33") if r["task"] in f.TASKS]
        for rows in (trials[:-1], trials + trials[:1], trials[:-1] + trials[:1],
                     [dict(trials[0], task="sqlite-db-truncate")] + trials[1:]):
            with self.assertRaises(ValueError):
                f._point("33", rows, {})

    def test_no_silent_fallback_for_recent_series(self):
        trials = f._read("34")
        for change in (dict(stop="budget"), dict(verdict="interrupted"), dict(panel="repository-local"),
                       dict(reserve_usd="0.001"), dict(usd_with_reserves="0.000000001"),
                       dict(usd_with_reserves="NaN"), dict(usd_with_reserves="0")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                f._point("34", [dict(trials[0], **change)] + trials[1:], {})

    def test_incomplete_or_wrong_references(self):
        with patch.object(f.compare, "numbers", return_value={}), self.assertRaises(ValueError):
            f.rows()
        with patch.object(f.compare, "inputs", return_value=({}, {f.compare.prices.TB: []})):
            with self.assertRaises(ValueError):
                f.rows()

    def test_wrong_protocol_or_build(self):
        for key in ("candidate", "effort", "model", "protocol"):
            trials = f._read("26")
            trials[0][key] = "changed"
            with patch.object(f, "_read", return_value=trials), self.assertRaises(ValueError):
                next(f._trials())

    def test_immutable_inputs(self):
        with patch.object(f.progress.ROOT.__class__, "read_text", return_value="mutated"):
            with self.assertRaises(ValueError):
                f._read("34")

    def test_reference_and_candidate_cannot_be_swapped(self):
        raw = f._read("35")
        raw[0]["arm"] = "candidate"
        original = f._read
        with patch.object(f, "_read", side_effect=lambda label: raw if label == "35" else original(label)):
            with self.assertRaises(ValueError):
                f.rows()


if __name__ == "__main__":
    unittest.main()
