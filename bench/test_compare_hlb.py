"""Local unit tests. No benchmark inputs, task solutions or API calls."""
import unittest

from compare_hlb import TASKS, compare, parse_scores


def records(n=1):
    return [{"task": t, "attempt": str(i + 1), "verdict": "pass" if i == 0 else "fail"}
            for t in TASKS for i in range(n)]


class PanelTests(unittest.TestCase):
    def test_paired_task_rate(self):
        ref = parse_scores(records(3), reference=True)
        a, b = compare(parse_scores(records()), {"other": ref})
        self.assertEqual(a["mean_task_rate"], 1)
        self.assertEqual(b["bird_minus_reference_pp"], 66.66667)

    def test_unscored_reference_is_not_a_failure(self):
        extra = {"task": TASKS[0], "attempt": "", "verdict": "infra-excluded"}
        self.assertEqual(parse_scores([extra, *records(3)], reference=True), parse_scores(records(3)))

    def test_incomplete_or_duplicate_data_refused(self):
        for rows in [records()[:-1], records() * 2, records(3)[:-1], [], records()[1:],
                     [dict(r, verdict="infra-excluded") for r in records()]]:
            with self.assertRaises(ValueError):
                parse_scores(rows)
        with self.assertRaises(ValueError):
            parse_scores(records(), reference=True)


if __name__ == "__main__":
    unittest.main()
