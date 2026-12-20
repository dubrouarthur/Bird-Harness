"""Fixed three-attempt reliability, episode accounting and uncertainty."""
from fractions import Fraction as F
from unittest import TestCase
from unittest.mock import patch

from random20 import complete, draw, reliability as rel, results


class Reliability(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [results.read(results.HERE / f"trials{s}.csv") for s in ("35", "52")]
        cls.both = rel.assemble(*cls.rows)
        cls.summary = rel.aggregate(cls.both)

    def test_three_trials(self):
        self.assertEqual(rel.rates([0, 1, 2, 3]), (F(1,4), F(1,2), F(3,4)))
        for malformed in ([], [4], [-1], [2.0], [True], [None], [0,""]):
            with self.assertRaises(ValueError):
                rel.rates(malformed)

    def test_reordering_does_not_pair_by_position(self):
        self.assertEqual(rel.assemble(*[rows[::-1] for rows in self.rows]), self.both)
        with self.assertRaises(ValueError):
            rel.assemble([*self.rows[0],self.rows[0][0]], self.rows[1])

    def test_no_missing_strata_or_partial_tasks(self):
        self.assertEqual([len(self.both[k][0]) for k in draw.SIZES], [7,9])
        self.assertEqual(rel.assemble([], self.rows[1]), {})
        sliced = {k:v for k,v in self.both.items() if k=="deep-swe"}
        for fn in (rel.aggregate, rel.paired_interval):
            with self.assertRaises(ValueError):
                fn(sliced)
        terminal = self.both["terminal-bench-2.1"][0][0]
        a = [dict(r, status="infra") if r["task"]==terminal and r["attempt"]=="2" else r
             for r in self.rows[0]]
        reduced = rel.assemble(a, self.rows[1])
        self.assertNotIn(terminal, reduced["terminal-bench-2.1"][0])

    def test_local_scores_and_references(self):
        for suite in draw.SIZES:
            _, scores = complete.rates(*self.rows, suite)
            for h in scores:
                self.assertEqual(self.summary[suite][h][1], scores[h])
        m = self.summary["Macro"]
        self.assertEqual(m["before"], (F(1,7), (F(11,21)+F(1,27))/2, (F(5,7)+F(1,9))/2))
        self.assertEqual(m["after"], (F(1,14), F(4,21), F(5,14)))
        self.assertEqual(m["deepseek-harness"][:2], ((F(3,7)+F(4,9))/2, (F(13,21)+F(20,27))/2))
        self.assertEqual(m["goose"][2], 1)
        for i in range(3):
            score = {name: t[i] for name,t in m.items()}
            self.assertTrue(complete.describe(score, "after").endswith(" · 26/26"))

    def test_fixed_seed_intervals(self):
        self.assertEqual(rel.paired_interval(self.both, "after"), (0,0))
        for key, lo, hi in (("before", -0.208994708995, 0.02380952381),
                            ("deepseek-harness", -0.621693121693, -0.349140211640)):
            actual = rel.paired_interval(self.both, key)
            self.assertAlmostEqual(actual[0], lo, places=10)
            self.assertAlmostEqual(actual[1], hi, places=10)

    def test_constant_suite_differences_have_no_spread(self):
        fixed = {k: (list(range(n)), {"after": [score]*n, "before": [0]*n})
                 for k,n,score in zip(draw.SIZES, (2,6), (3,0), strict=True)}
        self.assertEqual(rel.paired_interval(fixed), (.5,.5))

    def test_open_reservations_hide_inference_totals(self):
        fake = [{"slot":"1","replaced":"0","reserved_usd":"0.17"}]
        with patch.object(rel.diagnostics, "incidents", return_value=fake):
            rows = [s for s in rel.report() if s.startswith("| Bird ")]
            self.assertEqual(len(rows), 2)
            self.assertTrue(all(s.endswith(" | — | — |") for s in rows))

    def test_report_cost_and_local_labels(self):
        if [s for s,_ in results.entries()][-2:] != ["35", "52"]:
            self.skipTest("The presentation now tracks a newer pair of snapshots")
        page = "\n".join(rel.report())
        self.assertIn("| Bird 35 | 48 | 12 | 7553 | 460,3 | 2,40776 | 0,20065 |", page)
        self.assertIn("| Bird 52 | 48 | 8 | 5727 | 295,3 | 1,71109 | 0,21389 |", page)
        self.assertIn("Cet intervalle contient zéro", page)
        self.assertIn("classement officiel", page)
        self.assertIn("95%", rel.brief(True, "test")[0])
        self.assertIn("95 %", rel.brief(False, "test")[0])
