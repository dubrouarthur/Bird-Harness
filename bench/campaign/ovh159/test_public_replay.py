"""Offline checks on aggregate identities and synthetic event boundaries."""

import csv
import hashlib
import unittest

from ovh159 import public_replay as r


class PublicReplayTest(unittest.TestCase):
    def test_frozen_cohort(self):
        self.assertEqual(hashlib.sha256(r.FILE.read_bytes()).hexdigest(), r.CSV_PIN)
        with r.FILE.open() as stream:
            rows = list(csv.DictReader(stream))
        r.verify(rows)
        for name, counts in zip(r.HARNESSES, [(3312, 0, 0), (1776, 1, 2)], strict=True):
            group = [x for x in rows if x["harness"] == name]
            self.assertEqual(len(group), 33)
            self.assertEqual(
                tuple(
                    sum(x[k] for x in group)
                    for k in ("complete", "repeat", "identical_triplet")
                ),
                counts,
            )
        self.assertFalse(any(x["cycle"] or (x["passed"] and x["repeat"]) for x in rows))
        with self.assertRaises(ValueError):
            r.verify(rows[:-1])
        rows[0]["sha256"] = rows[1]["sha256"]
        with self.assertRaises(ValueError):
            r.verify(rows)

    def test_alignment(self):
        a, b = ({"tool_call_id": key} for key in ("a", "b"))
        x, y = ({"source_call_id": key, "content": key} for key in ("a", "b"))
        self.assertEqual(
            r.linked([a, b], [y, x]), ((r.digest("a"), r.digest("b")), False)
        )
        self.assertEqual(r.linked([a], [{"content": "C"}]), ((r.digest("C"),), True))
        for output in [[x], [x, x], [x, {"content": "b"}], [x, {**y, "content": ""}]]:
            self.assertEqual(r.linked([a, b], output), ((), False))

    def test_group_barriers(self):
        seen = []

        class Spy:
            def observe(self, actions, results, *, changed):
                seen.append((actions, results, changed))
                return ""

        read = {
            "tool_call_id": "a",
            "function_name": "read",
            "arguments": {"path": "A"},
        }
        write = {
            "tool_call_id": "b",
            "function_name": "write",
            "arguments": {"path": "B"},
        }
        result = {"source_call_id": "a", "content": "example"}
        rows = [
            {"tool_calls": [read], "observation": {"results": [result]}},
            {"tool_calls": [read, write]},
            {"tool_calls": [read]},
            {},
        ]
        counts = r.measure(rows, Spy)
        self.assertEqual(counts["complete"], 1)
        self.assertEqual(counts["turns"], 3)
        self.assertEqual(counts["actions"], 4)
        self.assertEqual(counts["edit_barrier"], 1)
        self.assertEqual(counts["unlinked_barrier"], 1)
        self.assertEqual(seen[0][1], (r.digest("example"),))
        self.assertEqual(seen[1][1], ("constant",))
        self.assertEqual(seen[2][1], ("error:" + r.digest("example"),))
        self.assertEqual(
            seen[3:], [((), (), flag) for flag in [True, False, True] for _ in range(3)]
        )
