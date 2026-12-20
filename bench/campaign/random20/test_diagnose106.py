"""Non-regression checks for the delivery failures reported in iteration 106."""
import unittest
from pathlib import Path

try:
    from . import diagnose106 as d
except ImportError:
    import diagnose106 as d


class Diagnosis(unittest.TestCase):
    def test_completed_history(self):
        before, _ = d.compare()
        self.assertEqual(before, dict(trials=58, tasks=11, solved=0, calls=15481, empty=40,
                                      dirty=21, clean=18, unknown=1, empty_calls=8013,
                                      any_new=16, regressions=4))

    def test_two_public_panels(self):
        n, public = d.leaders(19)
        self.assertEqual((n, public["go_run"], public["go_test"], public["calls"]),
                         (25, (0, 0, 14), (3, 7, 14), (51, 76, 146)))
        n, public = d.leaders(17)
        self.assertEqual((n, public["calls"], public["edits"]), (5, (178, 203, 222), (54, 66, 100)))
        self.assertEqual([sum(h[i] for h in d.p.REFERENCE.values()) for i in [17, 19]], [5, 21])

    def test_python_evidence(self):
        row = d.p.experiments()[105][17]
        self.assertEqual((row["calls"], row["stop"], row["counters"]["stop_idle"]), (58, "no_progress", 1))
        self.assertFalse(row.get("submit_offered"))
        self.assertEqual(row["tree_counts"], dict(untracked=1, staged=0, unstaged=0))
        self.assertEqual((row["patch"], row["f2p_passed"], row["p2p_passed"]), (0, 0, 1286))

    def test_table_matches_receipts(self):
        report = Path(d.__file__).with_name("trajectories100.md").read_text()
        self.assertIn(d.render(), report)

    def test_patch_and_grades_after_snapshot_change(self):
        python, go = (d.p.experiments()[106][i] for i in [17, 19])
        self.assertTrue(python["fallback"])
        self.assertEqual(python["tools"]["submit_ok"], 1)
        self.assertEqual((python["patch"], python["f2p_passed"], python["p2p_passed"]), (28428, 47, 1286))
        self.assertEqual((go["calls"], go["tools"]["test_with_pipe"], go["f2p_passed"]), (199, 74, 19))
        for row in (python, go):
            self.assertFalse(row["dirty"])
            self.assertEqual(row["reward"], 0)

    def test_public_edit_pair_admission_only(self):
        import csv
        with Path(d.__file__).with_name("rpv107.csv").open() as f:
            data = list(csv.DictReader(f))
        self.assertEqual(len(data), 818)
        self.assertEqual({row["version"] for row in data}, {"107"})
        same = [r for r in data if r["same"] == "1" and r["relative"] != "format"]
        other = [r for r in data if r["same"] == "0"]
        self.assertEqual((len(same), len(other)), (542, 223))
        self.assertEqual([sum(r[k] == "admitted" for r in same) for k in ("literal", "relative")], [17, 541])
        self.assertFalse(any(r["relative"] == "admitted" for r in other))

    def test_graph_first_independent_success(self):
        row = d.p.experiments()[107][19]
        self.assertEqual((row["reward"], row["patch"], row["dirty"]), (1, 32788, False))
        self.assertEqual((row["f2p_passed"],row["f2p_total"]), (20, 20))
        self.assertEqual((row["p2p_passed"],row["p2p_total"]), (17, 17))
        self.assertEqual((row["counters"]["stale_checks"], row["open_issue"]), (39, True))

    def test_cycles_panel(self):
        from statistics import median
        rows = d.p.pinned("cycles109.csv", "998aa43d65d17c3760085a7d8477caa5c99f4e2e2a5782524de2d18c78f86d15")
        self.assertEqual(len(rows), len({r["sha256"] for r in rows}))
        self.assertEqual({r["sha256"] for r in rows}, {r["sha256"] for r in d.phases.read()})
        for result, n, long_runs in (("pass", 176, 21), ("fail", 121, 14)):
            group = [r for r in rows if r["verdict"] == result]
            self.assertEqual(len(group), n)
            self.assertEqual(sum(int(r["longest_between_edits"]) >= 8 for r in group), long_runs)
        go = [r for r in rows if r["slot"] == "19" and r["verdict"] == "pass"]
        self.assertEqual(len(go), 25)
        self.assertTrue(all(int(r["go_no_run_selector"]) for r in go))
        sizes = [int(r["longest_between_edits"]) for r in go]
        self.assertEqual((median(sizes),max(sizes)), (3,7))

    def test_partial_gains_are_not_full_passes(self):
        for version, slot, calls, new, old in [(107,17,303,63,1286), (108,15,210,128,3134)]:
            row = d.p.experiments()[version][slot]
            self.assertEqual((row["calls"],row["f2p_passed"],row["p2p_passed"]), (calls,new,old))
            self.assertEqual((row["p2p_total"],row["reward"]), (old,0))
            self.assertLess(row["f2p_passed"],row["f2p_total"])
