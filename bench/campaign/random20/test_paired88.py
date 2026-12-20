from fractions import Fraction
import unittest
from xml.etree import ElementTree

try:
    from . import paired88 as p
except ImportError:
    import paired88 as p


class Paired(unittest.TestCase):
    def test_equal_weight_by_task_and_suite(self):
        # A three-attempt failure and a one-attempt success weigh the same.
        verdicts = {1: 0, 21: 0, 41: 0, 8: 1, 4: 1}
        self.assertEqual(p.score(verdicts, verdicts), Fraction(3, 4))

    def test_unmatched_rows_do_not_move_rank_or_cost(self):
        rows = p.read()
        _, slots = p.group(rows)
        self.assertEqual(p.panel([r for r in rows if r["slot"] in slots]), p.panel(rows))

    def test_reject_ambiguous_receipts(self):
        rows = p.read()
        with self.assertRaises(ValueError):
            p.group(rows+rows[:1])
        for k, v in (("slot", 0), ("task", ""), ("v", 85), ("revision", "x"), ("attempt", "5"),
                     ("elapsed", float("nan")), ("nano", -1), ("calls", 0), ("reward", True)):
            with self.subTest(k=k), self.assertRaises(ValueError):
                p.group([dict(rows[0], **{k:v})]+rows[1:])

    def test_no_pass_for_empty_patch_or_failed_suite(self):
        rows = p.read()
        for row in rows:
            if row["slot"] in (1, 4) and row["v"] == 87:
                row["reward"] = 1
                with self.assertRaises(ValueError):
                    p.group(rows)
                row["reward"] = 0

    def test_dashboard_artifacts(self):
        ElementTree.fromstring(p.chart())
        self.assertEqual(p.chart(), (p.HERE / "paired88.svg").read_text())
        self.assertEqual(p.details(), (p.HERE / "paired88.md").read_text())
        self.assertIn("585", p.details())
        for en in (True, False):
            self.assertIn("26", "\n".join(p.brief(en, "bench")))

    def test_pilots_never_feed_the_reference(self):
        exp = p.experiments()
        self.assertTrue(exp[89] and exp[90])
        pilot = exp[89][1]
        with self.assertRaises(ValueError):
            p.panel(p.read() + [pilot])
        with self.assertRaises(ValueError):
            p.group([dict(pilot, v=90)], versions=p.PILOTS, matched=False)
        with self.assertRaises(ValueError):
            p.group([pilot, pilot], versions=p.PILOTS, matched=False)
        self.assertEqual(set(p.panel(p.read())["macro"]["bird"]), {86, 87})
        self.assertIn("receipts89.json", p.details())

    def test_matched_pilot_plot_is_derived_from_complete_verdicts(self):
        points = ElementTree.fromstring(p.chart()).findall(".//{*}text")
        arms = {**p.group(p.read())[0], **p.experiments()}
        common = {v: [d[i] for i in (4, 9, 10)] for v, d in sorted(arms.items()) if {4,9,10} <= d.keys()}
        self.assertEqual([x.text for x in points if x.text.startswith("v")], [f"v{v}" for v in common])
        for key, total in [("reward", 3), ("f2p_passed", 180)]:
            labels = [x.text for x in points if x.text.endswith(f"/{total}") and x.text[0].isdigit()]
            self.assertEqual(labels, [f"{sum(r[key] for r in runs)}/{total}" for runs in common.values()])

    def test_partial_pilot_never_adds_a_zero(self):
        from unittest.mock import patch
        with patch.object(p, "experiments", return_value={99: {4: {}, 10: {}}}):
            self.assertNotIn(">v99<", p.chart())
            self.assertNotIn("| Bird 99 |", "\n".join(p.matched_diagnostics(True)))

    def test_first_round_excludes_incomplete_versions_and_ignores_repeats(self):
        from unittest.mock import patch
        rows = p.read()
        complete = set(range(1, 21))
        for en in (True, False):
            result = p.first_panel(en)
            self.assertIn("20/585", "\n".join(result))
            with patch.object(p, "read", return_value=[r for r in rows if r["slot"] in complete]):
                self.assertEqual(p.first_panel(en), result)
            with patch.object(p, "read", return_value=[r for r in rows if r["v"] != 86 or r["slot"] != 3]):
                self.assertNotIn("Bird 86", "\n".join(p.first_panel(en)))


class RecentResults(unittest.TestCase):
    def test_terminal_first_attempt_does_not_change_deepswe(self):
        from unittest.mock import patch
        rows = {117: {4: dict(reward=0, calls=90, nano=23), 1: dict(reward=1, calls=22, nano=61),
                      21: dict(reward=0, calls=9, nano=9)}}
        with patch.object(p, "experiments", return_value=rows):
            lines = p.recent_grades(True, ".")
        scores = [s for s in lines if s.startswith("| [H117]")]
        self.assertEqual(len(scores), 2)
        self.assertIn("1/11 | 0.9% | 0/1", scores[0])
        self.assertIn("1/9 | 1.1% | 1/1", scores[1])
        self.assertIn("| 22 |", scores[1])

    def test_candidate_is_pinned_and_only_graded_first_attempts_are_ranked(self):
        from unittest.mock import patch
        if __package__:
            from . import coverage116
        else:
            import coverage116

        revision = "afb246f8f5c07801cd3d7697d2a7079b1fe1395e"
        rows = [dict(p.experiments()[117][15], v=119, revision=revision)]
        data = p.group(rows, versions=p.PILOTS, matched=False)[0]
        with self.assertRaisesRegex(ValueError, "revision"):
            p.group([dict(rows[0], revision=p.PILOTS[117])], versions=p.PILOTS, matched=False)
        with patch.object(p, "experiments", return_value={119: {}}):
            self.assertNotIn("[H119]", "\n".join(p.recent_grades(True, ".")))
            self.assertNotIn("137/137", coverage116.report())
        with patch.object(p, "experiments", return_value=data):
            report = coverage116.report()
            header = next(line for line in report.splitlines() if line.startswith("| Tâche"))
            self.assertIn("H119", header)
            task_rows = [line for line in report.splitlines() if line.startswith("| " + p.PLAN[15]["task"])]
            self.assertEqual(len(task_rows), 1)
            self.assertEqual(task_rows[0].count("|"), header.count("|"))
            self.assertIn("137/137 · 3134/3134 · résolu", task_rows[0])
            for en in (True, False):
                scores = [line for line in p.recent_grades(en, ".") if line.startswith("| [H119]")]
                self.assertEqual(len(scores), 1)
                self.assertIn(revision, scores[0])
                self.assertIn("1/11 | 0.9% | 1/1", scores[0])
