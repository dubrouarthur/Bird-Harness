import unittest

from random20.analysis132 import samples, summary
from random20.sequence132 import measure


def step(*cmds):
    return {
        "tool_calls": [
            {"function_name": "bash", "arguments": {"command": s}} for s in cmds
        ]
    }


class Sequences(unittest.TestCase):
    def test_span_ends_at_first_later_commit(self):
        edit = step("cat > main.py")
        clip = [
            step("pytest test_one.py"),
            edit,
            *[step(f"echo {i}") for i in range(9)],
            edit,
            step("pytest test_a.py"),
            step("pytest test_b.py", "git diff"),
            step("git commit -m sample"),
            step("git diff"),
        ]
        r = measure(clip)
        self.assertEqual(
            (
                r["longest_distinct"],
                r["commands"],
                r["distinct"],
                r["review_after_suite"],
                r["modules"],
                r["grouped"],
                r["committed"],
            ),
            (9, 3, 3, 1, 2, 1, 1),
        )
        self.assertNotIn("main.py", repr(r))
        self.assertEqual(measure([*clip, edit])["committed"], 0)

    def test_no_order_within_one_turn(self):
        r = measure(
            [
                step("cat > x"),
                step("git diff", "pytest test_a.py"),
                step("git commit -m a", "git status"),
            ]
        )
        self.assertEqual(r["review_after_suite"], 0)
        self.assertEqual(r["commands"], 2)
        r = measure([step("cat > x", "git commit -m a")])
        self.assertEqual((r["edited"], r["committed"]), (1, 0))

    def test_pinned_observations(self):
        rows = samples()
        self.assertEqual(
            summary([r for r in rows if r["passed"]]),
            (213, 190, 121, 38, 118, 4, 83, 0),
        )
        self.assertEqual(
            summary([r for r in rows if not r["passed"]]),
            (183, 134, 91, 22, 73, 3, 66, 0),
        )


class MatchedBird(unittest.TestCase):
    def test_comparable_first_attempts(self):
        from random20.analysis132 import bird

        totals, groups = bird()
        self.assertEqual(totals["H119"], (4, 3288, 324963751, 1128031, 343))
        self.assertEqual(totals["openhands-sdk"][:2], (10, 1336))
        self.assertEqual(groups[0][:3], (7, 0, 0))
        self.assertEqual(groups[1][:3], (4, 1, 4))

    def test_eicrud_is_a_diagnostic_pair(self):
        import json
        from random20.paired88 import HERE, PLAN

        one, two = json.loads((HERE / "diagnostic132.json").read_text())
        self.assertEqual(PLAN[32]["task"], "eicrud-keyset-pagination-cursor")
        self.assertFalse(one["wire114"])
        self.assertTrue(two["wire114"])
        self.assertNotEqual(one["job"], two["job"])
        for r in (one, two):
            self.assertEqual((r["slot"], r["v"], r["reward"]), (32, 114, 0))
            self.assertEqual(r["turns_with_usage"], r["calls"] if r["wire114"] else 0)
            self.assertEqual((r["f2p_total"], r["p2p_total"]), (14, 168))
            self.assertTrue(r["local_loopback"])
