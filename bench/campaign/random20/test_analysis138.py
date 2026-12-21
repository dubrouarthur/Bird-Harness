"""Pin the independent outcomes. No model calls, tasks or raw actions needed."""

import unittest

from random20 import analysis125, analysis136
from random20 import analysis138 as audit


class PublicSignals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.markers = analysis136.public()
        cls.checks = analysis125.sample()
        cls.rows = audit.join(cls.markers, cls.checks)

    def test_window(self):
        self.assertEqual(
            audit.signals(self.rows),
            {
                "trials": 165,
                "both": 109,
                "mention_only": 21,
                "command_only": 12,
                "neither": 23,
                "selected": 116,
                "filtered": 104,
                "favorable": 71,
                "clear": 65,
                "failed_among_clear": 20,
            },
        )
        for name, expected in [
            ("openhands-sdk", (20, 7)),
            ("deepseek-harness", (23, 5)),
            ("claude-code", (17, 6)),
            ("codex", (4, 2)),
            ("mini-swe-agent", (1, 0)),
        ]:
            totals = audit.signals([r for r in self.rows if r["harness"] == name])
            self.assertEqual((totals["clear"], totals["failed_among_clear"]), expected)

    def test_identity_collision_or_missing_evidence(self):
        first, *rest = self.markers
        for diff in (
            {"sha256": rest[0]["sha256"]},
            {"attempt": 4},
            {"turns": -1},
            {"last_edit": 0},
            {"passed": 1 - first["passed"]},
            {"slot": 0},
        ):
            with self.subTest(diff=diff), self.assertRaises(ValueError):
                audit.join([first | diff, *rest], self.checks)
        with self.assertRaises(ValueError):
            audit.join(self.markers, self.checks[1:])

    def test_same_tasks_and_first_attempt_only(self):
        for version, count, result, peer, marker, failed in [
            (117, 10, (4, 2689), (9, 1154), 5, 3),
            (119, 11, (4, 3288), (10, 1336), 6, 2),
            (120, 11, (1, 3117), (10, 1336), 5, 4),
        ]:
            n, pairs, seen, missed = audit.paired(self.markers, version)
            self.assertEqual(
                (n, pairs["Bird"], pairs["openhands-sdk"], seen, missed),
                (count, result, peer, marker, failed),
            )
        with self.assertRaises(ValueError):
            audit.paired([r for r in self.markers if r["attempt"] != 1], 119)

    def test_disjoint_jobs(self):
        amounts, unknown = audit.inference()
        self.assertEqual(
            amounts["graded"], {"slots": 26, "calls": 3587, "nano": 1485254812}
        )
        self.assertEqual(
            amounts["partial"], {"slots": 8, "calls": 1157, "nano": 470278448}
        )
        self.assertEqual(unknown, 17)
