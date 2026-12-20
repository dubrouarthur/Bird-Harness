import unittest

try:
    from . import causes114 as c
except ImportError:
    import causes114 as c


class Diagnoses(unittest.TestCase):
    def test_public_actions(self):
        rows = c.actions()
        for verdict, stats in (("pass", (96, 67, 89, 93, 85, 100)), ("fail", (69, 53, 62, 67, 55, 114))):
            self.assertEqual(c.aggregate([r for r in rows if r["verdict"] == verdict]), stats)

    def test_fixed_failures_and_counterexample(self):
        pilots = c.p.experiments()
        rows = [pilots[107][i] for i in c.FIXED]
        misses = [r for r in rows if c.failure(r) == "nouveaux tests incomplets"]
        self.assertEqual([r["slot"] for r in misses], [9, 10, 14, 17])
        self.assertEqual(sum(r["p2p_passed"] for r in misses), 3181)
        self.assertEqual(sum(r["f2p_total"] - r["f2p_passed"] for r in misses), 36)
        self.assertEqual(sum(r["tools"]["looks_test"] for r in rows), 358)
        self.assertEqual(sum(r["tools"]["test_with_pipe"] for r in rows), 331)
        self.assertEqual(sum(r["tools"]["test_with_pipe"] for r in rows if r["reward"]), 88)
        self.assertTrue(all(r["open_issue"] for r in rows))
        self.assertTrue(all(r["last_test_like"] > r["last_write_ok"] for r in misses))

    def test_first_clack_grade(self):
        r = c.p.experiments()[114][9]
        self.assertEqual((r["reward"], r["calls"], r["f2p_passed"], r["f2p_total"]), (0, 111, 65, 82))
        self.assertEqual((r["p2p_passed"], r["p2p_total"], r["dirty"]), (643, 643, False))
        self.assertEqual(r["postgrade_classes"], {"assertion": 17})
        self.assertEqual((r["counters"]["open_checks"], r["counters"]["stale_checks"]), (23, 18))
        self.assertEqual((r["last_write_ok"], r["last_diff_or_status"], r["first_commit_observed"],
                          r["last_test_command"]), (98, 101, 104, 110))

    def test_three_common_first_attempts(self):
        from unittest.mock import patch
        a = c.p.experiments()
        rows = [a[114][s] for s in (9, 15, 19)]
        self.assertEqual(sum(r["p2p_passed"] for r in rows), 3794)
        self.assertEqual(sum(r["postgrade_classes"]["assertion"] for r in rows), 26)
        self.assertEqual(sum(r["counters"]["stale_checks"] for r in rows), 43)
        self.assertEqual(sum(r["counters"]["open_checks"] for r in rows), 48)
        short = {s: a[114][s] for s in (9, 15, 19)}
        # Add an affected first attempt and a repeat. Neither goes into this pair.
        with patch.object(c.p, "experiments", return_value={107: a[107], 114: {**short, 18:{}, 52:{}}}):
            panel = "\n".join(c.p.current_panel(True, "bench"))
            self.assertIn("4/11", panel)
            self.assertIn("H107 | 2/3 | 223/239 | 672 | 0.2908 | =4/26", panel)
            self.assertIn("H114 | 0/3 | 213/239 | 420 | 0.1625 | =25/26", panel)

    def test_diagnostic_stays_separate(self):
        row = c.p.experiments()[113][52]
        self.assertEqual((row["calls"], row["f2p_passed"], row["f2p_total"], row["p2p_passed"],
                          row["patch"], row["reward"]), (158, 10, 14, 168, 21145, 0))
        self.assertEqual(c.p.PLAN[52]["attempt"], "3")
        self.assertIn(c.show(), (c.p.HERE / "diagnostic114.md").read_text())
