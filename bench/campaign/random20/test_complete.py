import unittest
from fractions import Fraction

from random20 import complete, draw, results
from twelve.leaderboard import DISPLAY


class CompletedTests(unittest.TestCase):
    def setUp(self):
        self.suite = list(draw.SIZES)[0]
        rows = results.read(results.HERE/"trials35.csv")
        self.name = next(r["task"] for r in rows if r["benchmark"] == self.suite)
        self.win = [dict(r, status="pass") for r in rows if r["task"] == self.name]
        self.loss = [dict(r, status="fail") for r in self.win]

    def test_same_three(self):
        names, scores = complete.rates(self.win, self.loss, self.suite)
        self.assertEqual(names, {self.name})
        self.assertEqual(scores["before"], 1)
        self.assertEqual(scores["after"], 0)
        self.assertEqual(len(scores), len(DISPLAY)+2)

    def test_incomplete(self):
        for other in (self.win[:2], [*self.loss[:2],dict(self.win[2], status="infra")], []):
            self.assertEqual(complete.rates(self.win,other,self.suite), (set(), {}))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            complete.common(self.loss, [self.win[1]]*3, self.suite)

    def test_ranks_bird_not_competing_with_itself(self):
        values = dict.fromkeys(DISPLAY, Fraction(1,2))
        values.update(before=Fraction(1), after=Fraction(1,2))
        self.assertIn("=1/26", complete.describe(values,"after"))
        values["after"] -= Fraction(1,10**6)
        self.assertIn("26/26", complete.describe(values,"after"))
