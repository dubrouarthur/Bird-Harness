import unittest

from evolution import paired, read


class PairedResults(unittest.TestCase):
    def setUp(self):
        self.rows = read("trials.csv")

    def test_self(self):
        r = paired(self.rows, self.rows)
        self.assertEqual((r["before"]["passed"], r["points"], r["p"]), (8, 0, 1))

    def test_outside_scores_do_not_change_panel(self):
        r = paired(self.rows, [x for x in self.rows if x["verdict"] != "diagnostic"])
        self.assertEqual(r["points"], 0)

    def test_missing_duplicate_or_mixed_runs_fail_closed(self):
        for rows in [self.rows[:-1], self.rows + self.rows[-1:]]:
            with self.assertRaises(ValueError):
                paired(self.rows, rows)
        for key, value in [("candidate", "other"), ("protocol", "long"), ("usd_with_reserves", "nan"),
                           ("verdict", "infra"), ("seconds", "-1")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                paired(self.rows, self.rows[:-1] + [{**self.rows[-1], key: value}])

    def test_longer_generations_need_a_separate_comparison(self):
        with self.assertRaises(ValueError):
            paired(self.rows, [dict(t, protocol="long") for t in self.rows])

    def test_infrastructure_must_be_named_and_excluded_on_both_sides(self):
        rows = [dict(t, verdict="infra") if t["task"] == "largest-eigenval" else t for t in self.rows]
        with self.assertRaises(ValueError):
            paired(self.rows, rows)
        result = paired(self.rows, rows, allow_infra=True)
        self.assertEqual(result["excluded"], ["largest-eigenval"])
        self.assertEqual(result["before"]["n"], 17)
        self.assertEqual(result["after"]["n"], 17)
        self.assertEqual(result["points"], 0)
