import unittest

from evolution import read
from repetitions import interval, relative, summarize


class ThreeAttempts(unittest.TestCase):
    def setUp(self):
        self.rows = read("three26.csv")
        self.base = read("paired26.csv")

    def test_corrected_scores_and_intervals(self):
        a = summarize(self.rows[::-1], self.base)
        b = summarize(read("three27.csv"), read("paired27.csv"))
        self.assertEqual((a["round"], b["round"]), ([2, 3, 4], [3, 4, 3]))
        self.assertEqual((a["task"], b["task"]), ([3, 3, 1, 2], [2, 3, 2, 3]))
        self.assertEqual((a["wins"], b["wins"]), (9, 10))
        self.assertEqual((a["all"], b["all"]), (2, 2))
        self.assertEqual((a["any"], b["any"]), (4, 4))
        self.assertEqual(interval(a, a), (0, 0))
        self.assertEqual(interval(a, b), (-100/6, 100/3))
        self.assertEqual(relative(a, a), [100, 100])
        self.assertAlmostEqual(relative(a, b)[0], 85.02706, 4)

    def test_missing_duplicate_or_changed_first_attempt(self):
        for rows in (self.rows[:-1], self.rows[:-1] + self.rows[4:5], [dict(self.rows[0], verdict="fail")] + self.rows[1:]):
            with self.assertRaises(ValueError):
                summarize(rows, self.base)

    def test_cannot_mix_configurations_or_count_an_unverified_run(self):
        for field, value in (("model", "different"), ("candidate", "other"), ("protocol", "other"),
                             ("stop", "local_deadline"), ("verdict", "infra"), ("seconds", "nan"),
                             ("seconds", "901"), ("seconds", "0"), ("calls", "0"), ("output_tokens", "-1"),
                             ("usd_with_reserves", "0"), ("usd_with_reserves", "nan"), ("usd_with_reserves", "0.213")):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                summarize(self.rows[:-1] + [dict(self.rows[-1], **{field:value})], self.base)

    def test_stalled_work_is_still_scored(self):
        rows = [r for r in self.rows if r["stop"] == "stuck"]
        self.assertEqual([(r["task"], r["verdict"]) for r in rows], [("sparql-university", "fail")])
        self.assertEqual(summarize(self.rows, self.base)["wins"], 9)
