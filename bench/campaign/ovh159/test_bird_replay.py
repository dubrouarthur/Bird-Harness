"""Observed measurements are not predictions of success under a different instruction."""

import inspect
import unittest

from ovh157 import diagnose as d
from ovh157 import summary as s
from ovh159 import bird_replay as b


class History(unittest.TestCase):
    def test_interruption_patterns(self):
        stats, patterns = b.measured()
        self.assertEqual(
            stats,
            {
                "sessions": 16,
                "initial_rejection_or_error": 3,
                "immediate_write": 10,
                "first_cut": 6,
                "immediate_second_cut": 2,
                "command_after_cut": 4,
                "empty_stops": 5,
                "stops_after_command": 3,
                "write_after_command": 1,
            },
        )
        self.assertEqual(
            {" ".join(k): v for k, v in patterns.items()},
            {
                "x rr w": 7,
                "f x rr w": 3,
                "x rr L L": 2,
                "x rr L x L L": 3,
                "x rr L x w": 1,
            },
        )

    def test_mismatched_event(self):
        data = s.frozen()
        actions = d.load("decisions.csv", d.REQUESTS)
        signals = d.load("signals.csv", d.SIGNALS)
        r = next(r for r in signals if r["observed"] == "project_run")
        r["observed"] = "project_write"
        with self.assertRaises(ValueError):
            b.classify(data, actions, signals)


class Simulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The stable branch can audit measurements without having H159 installed.
        try:
            from birds import standalone
        except ModuleNotFoundError as exc:
            if exc.name != "birds":
                raise
            raise unittest.SkipTest(
                "Prepend the H159 checkout root to PYTHONPATH"
            ) from None
        if "direct_git" not in inspect.signature(standalone.session).parameters:
            raise unittest.SkipTest("Prepend the H159 checkout root to PYTHONPATH")

    def test_no_replayed_actions(self):
        for pattern, observed, dispatches, calls, cuts, reminders in [
            ("x rr L L", 2, 3, 4, 3, [(4, "first"), (5, "second")]),
            ("x rr L x L L", 3, 4, 6, 4, [(4, "first"), (6, "first"), (7, "second")]),
            ("x rr L x w", 4, 5, 7, 3, [(4, "first"), (7, "check")]),
            ("f x rr w", 3, 4, 6, 2, [(6, "check")]),
            ("x rr w", 3, 4, 5, 2, [(5, "check")]),
        ]:
            with self.subTest(pattern=pattern):
                replay = b.compare(tuple(pattern.split()))
                self.assertEqual(replay["first_request_difference"], 1)
                before, after = replay["off"], replay["on"]
                self.assertEqual(before["requests"], calls)
                self.assertEqual(after["requests"], calls + int("w" not in pattern))
                self.assertEqual(before["dispatched"], dispatches)
                self.assertEqual(after["dispatched"], dispatches)
                self.assertEqual(after["observed"], observed)
                self.assertEqual(after["cuts"], cuts)
                self.assertEqual(after["repairs"], len(reminders))
                self.assertEqual(after["guidance"], reminders)
                self.assertEqual(
                    before["guidance"],
                    [
                        (n, "legacy_check" if k == "check" else "legacy")
                        for n, k in reminders
                        if k != "second"
                    ],
                )

    def test_one_extra_retry_for_entire_session(self):
        # Stress only. This extra pair of cuts is fabricated.
        stats, _ = b.probe(("x", "rr", "L", "L", "x", "L", "L"), True)
        self.assertEqual(stats["requests"], 7)
        self.assertEqual(stats["guidance"], [(4, "first"), (5, "second"), (7, "first")])
        self.assertEqual(stats["dispatched"], 4)
