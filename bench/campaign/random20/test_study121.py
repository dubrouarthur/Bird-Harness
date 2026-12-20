"""Panel integrity, timing and controls for the action study."""

import unittest

from random20 import events121 as e
from random20 import signals121 as s
from random20 import study121 as a


def step(*actions):
    return {
        "tool_calls": [
            {"function_name": n, "arguments": args, "tool_call_id": str(i)}
            for i, (n, args, _) in enumerate(actions)
        ],
        "observation": {
            "results": [
                {"source_call_id": str(i), "content": t}
                for i, (_, _, t) in reversed(list(enumerate(actions)))
            ]
        },
    }


EDIT = ("edit_file", {"content": "def test_case():\n    assert value"}, "")
TEST = ("bash", {"command": "pytest -q"}, "2 passed")
FAIL = ("bash", {"command": "pytest -q"}, "1 failed, 1 passed")


class Study(unittest.TestCase):
    def test_stable_comparison_excludes_missing_repetitions_and_other_suites(self):
        before = {
            "reward": 0,
            "p2p_passed": 20,
            "p2p_total": 20,
            "f2p_passed": 1,
            "f2p_total": 3,
            "calls": 11,
        }
        after = {**before, "p2p_passed": 19, "f2p_passed": 3, "calls": 10}
        data = {
            117: {4: before, 7: before, 24: before, 1: before},
            122: {4: after, 9: after, 24: after},
        }
        rows = [r for r in a.p.against_stable(data, True) if "H122" in r]
        self.assertEqual(
            rows, ["| DeepSWE 1.1 | H122 | 0/1 · 1/3 | 0/1 · 3/3 | -1 | -1 |"]
        )
        self.assertFalse(a.p.against_stable({117: {4: before}, 122: {7: after}}, True))
        after["p2p_total"] += 1
        with self.assertRaisesRegex(ValueError, "test totals"):
            a.p.against_stable(data, False)

    def test_digest_and_counts(self):
        rows = a.load()
        self.assertEqual(len({x["sha256"] for x in rows}), 720)
        self.assertEqual(len(a.contrast(rows, lambda x: x["calls"])), 129)
        a.enrich(rows)
        deep = [x for x in rows if "suite_actions" in x]
        self.assertEqual(len(deep), 396)
        self.assertEqual(a.ratio([x for x in deep if a.local(x)]), "92/165")
        self.assertEqual(a.ratio([x for x in deep if a.after(x)]), "190/323")
        self.assertEqual(a.ratio([x for x in deep if x["authored_early"]]), "35/56")

    def test_report_is_current(self):
        expected = (a.p.HERE / "pairs121.md").read_text()
        self.assertEqual("\n".join(a.report(a.load())) + "\n", expected)

    def test_one_vote_per_pair(self):
        rows = [
            {"harness": h, "slot": i, "passed": b, "x": v}
            for h, i, b, v in [
                ("A", 1, 1, 1),
                ("A", 1, 1, 3),
                ("A", 1, 0, 4),
                ("B", 1, 0, 4),
                ("A", 2, 1, 5),
                ("A", 2, 0, None),
            ]
        ]
        self.assertEqual(a.contrast(rows, lambda x: x["x"]), {(1, "A"): (2, 4)})

    def test_edit_test_in_one_turn_not_ordered(self):
        steps = [step(EDIT, TEST)]
        self.assertFalse(e.measure(steps)["final_retest"])
        self.assertFalse(s.measure(steps)["green_after_last"])
        self.assertTrue(s.measure(steps)["authored_early"])

    def test_same_scope_after_change(self):
        steps = [step(FAIL), step(EDIT), step(TEST)]
        profile = s.measure(steps)
        self.assertTrue(profile["recovered_scope"])
        self.assertTrue(profile["before_red"])
        self.assertTrue(e.measure(steps)["final_replay"])
        self.assertFalse(s.measure(steps + [step(EDIT)])["green_after_last"])
        self.assertFalse(e.measure(steps + [step(EDIT)])["final_replay"])
        self.assertFalse(s.measure([step(FAIL), step(TEST)])["recovered_scope"])

    def test_recover_by_call_id_and_prefer_failure(self):
        other = ("bash", {"command": "echo 'mock'"}, "OK")
        measured = s.measure([step(EDIT), step(FAIL, other)])
        self.assertEqual(measured["failures"], 1)
        self.assertFalse(measured["green_after_last"])
        self.assertTrue(measured["local_failed_last"])

    def test_missing_and_inconclusive(self):
        unknown = step(("bash", {"command": "pytest -q"}, "not collected"))
        missing = step(TEST)
        missing.pop("observation")
        m = s.measure([step(EDIT), unknown, missing])
        self.assertEqual(
            (m["suite_actions"], m["with_result"], m["ambiguous"], m["greens"]),
            (2, 1, 1, 0),
        )
        self.assertNotIn("not collected", str(m))

    def test_empty_and_reset(self):
        self.assertFalse(e.measure([])["turns"])
        steps = [step(TEST), step(TEST), step(EDIT), step(TEST)]
        self.assertEqual(e.measure(steps)["repeat_result"], 1)
        self.assertEqual(e.measure(steps)["repeats"], 1)


if __name__ == "__main__":
    unittest.main()
