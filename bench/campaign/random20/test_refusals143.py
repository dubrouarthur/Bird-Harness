"""Protect fixed slot matching, telemetry denominators and independent rewards."""

from unittest import TestCase

if __package__:
    from . import refusals143 as audit
else:
    import refusals143 as audit


class Refusals(TestCase):
    def setUp(self):
        self.arms = audit.paired88.experiments()

    def test_existing_receipts_balance(self):
        rows = list(audit.report(self.arms))
        for r in rows:
            self.assertEqual(
                r["trials"], r["grade_none"] + r["grade_some"] + r["grade_all"]
            )
            self.assertEqual(
                r["trials"],
                r["telemetry_both"] + r["telemetry_one"] + r["telemetry_neither"],
            )
            self.assertLessEqual(r["with_refusal"], r["refusal_known"])
            self.assertLessEqual(r["answer_no_issue"], r["answer"])
            if r["cohort"] in ("measured", "flipped"):
                self.assertEqual(r["telemetry_both"], r["trials"])
        initial = [
            r
            for r in rows
            if r["cohort"] == "observed"
            and r["arm"] == 117
            and r["benchmark"] != audit.DS
            and r["outcome"] == "fail"
        ]
        self.assertEqual(len(initial), 1)
        r = initial[0]
        self.assertEqual(
            (
                r["trials"],
                r["refusal_known"],
                r["with_refusal"],
                r["refused_events"],
                r["top_slots_counts"],
            ),
            (5, 3, 3, 29, "13=27 1=1 20=1"),
        )

    def test_partial_and_absent_are_not_zero(self):
        r = self.arms[117][1]
        rows = [
            {**r, "counters": c}
            for c in (
                {},
                {"runs": 5},
                {"runs_refused": 2},
                {"runs_refused": 0, "runs": 3},
            )
        ]
        out = audit.summary(rows, r["benchmark"])
        self.assertEqual(
            (out["telemetry_both"], out["telemetry_one"], out["telemetry_neither"]),
            (1, 2, 1),
        )
        self.assertEqual(
            (out["pct_with_refusal"], out["refused_events"], out["runs_with_both"]),
            (50, 2, 3),
        )
        unknown = audit.summary(rows[:2], r["benchmark"])
        self.assertEqual(
            (unknown["pct_with_refusal"], unknown["refused_events"]), ("", "")
        )

    def test_measured_pairs_drop_both_sides_of_missing_telemetry(self):
        selected = {
            117: {1: self.arms[117][1], 5: self.arms[117][5]},
            139: {1: self.arms[139][1], 5: self.arms[139][5]},
        }
        rows = {
            (group, side): [r["slot"] for r in data]
            for group, _, side, data in audit.cohorts(selected)
        }
        for side in selected:
            self.assertEqual(rows["paired", side], [1, 5])
            self.assertEqual(rows["measured", side], [1])
        del selected[139][5]
        pairs = [
            data for group, _, _, data in audit.cohorts(selected) if group == "paired"
        ]
        self.assertEqual([len(x) for x in pairs], [1, 1])

    def test_bad_values_and_repeat_are_rejected(self):
        r = self.arms[117][1]
        for extra in (
            {"attempt": "2"},
            {"reward": None},
            {"counters": {"runs_refused": -1}},
            {"open_issue": 1},
            {"counters": {"runs": True}},
        ):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                audit.scope({117: {1: {**r, **extra}}}, r["benchmark"])

    def test_flipped_only_compares_opposite_grades(self):
        selected = {v: {i: self.arms[v][i] for i in [1, 2, 6, 13]} for v in (117, 139)}
        flips = [
            [(r["slot"], r["reward"]) for r in rows]
            for group, _, _, rows in audit.cohorts(selected)
            if group == "flipped"
        ]
        self.assertEqual(flips, [[(2, 1), (13, 0)], [(2, 0), (13, 1)]])
