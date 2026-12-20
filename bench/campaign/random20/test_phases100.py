import unittest

try:
    from . import phases100 as p
except ImportError:
    import phases100 as p


class Sequences(unittest.TestCase):
    def setUp(self):
        self.rows = p.read()

    def test_exact_matching(self):
        self.assertEqual(len(p.groups(self.rows)), 99)
        self.assertEqual(p.paired(self.rows, "first_test"), (21, 1, 31, -2))
        self.assertEqual(p.paired(self.rows, "tests"), (33, 3, 17, 2))
        self.assertEqual(p.paired(self.rows, "same_file"), (18, 21, 14, 0))
        self.assertEqual(sum(int(r["explicit_pairs"]) for r in self.rows), 818)
        self.assertEqual(sum(int(r["same_file"]) for r in self.rows), 595)

    def test_go_first_attempt(self):
        task = [r for r in self.rows if r["slot"] == "19"]
        self.assertEqual(len(task), 27)
        first = [r for r in task if r["attempt"] == "1"]
        self.assertTrue(all(r["verdict"] == "pass" for r in first))
        solved = [r for r in task if r["verdict"] == "pass"]
        self.assertEqual(len(solved), 25)
        self.assertTrue(all(int(r["go_test"]) > 0 for r in solved))
        self.assertEqual(sum(int(r["focus"]) > 0 for r in solved), 24)

    def test_fail_closed(self):
        for changed in [self.rows[:-1], self.rows + [self.rows[0]]]:
            with self.assertRaises(ValueError):
                p.groups(changed)
        for key, value in [
            ("explicit_pairs", "-1"),
            ("first_test", "100000"),
            ("slot", "1"),
            ("verdict", "skip"),
            ("sha256", self.rows[1]["sha256"]),
        ]:
            with self.assertRaises(ValueError):
                p.groups([dict(self.rows[0], **{key: value})] + self.rows[1:])

    def test_timing_by_task(self):
        from statistics import median

        go = [
            int(r["calls"])
            for r in self.rows
            if r["slot"] == "19" and r["verdict"] == "pass"
        ]
        self.assertEqual((len(go), min(go), median(go), max(go)), (25, 51, 76, 146))
        koota = [r for r in self.rows if r["slot"] == "4"]
        self.assertEqual(sum(bool(int(r["last_commit"])) for r in koota), 27)
        wins = [int(r["calls"]) for r in koota if r["verdict"] == "pass"]
        losses = [int(r["calls"]) for r in koota if r["verdict"] == "fail"]
        self.assertEqual(
            (len(wins), min(wins), median(wins), median(losses)), (16, 106, 180, 147)
        )
