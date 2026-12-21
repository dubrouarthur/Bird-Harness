"""Public trace counts, frozen receipts, synthetic sessions. No model or network."""

import unittest

from random20 import paired88, shapes139


class Searches(unittest.TestCase):
    def test_pinned_public_actions(self):
        c = shapes139.audit()
        self.assertEqual(len(c), 6)
        total = c["total"]
        for key, value in dict(
            traces=165,
            traces_with_prefix=89,
            shell_search_prefix=1405,
            headtail=1146,
            native_grep=35,
            native_alternation_or_group=15,
            shell_simple=43,
            shell_quoted_addition=5,
            joined=1258,
            output_chars_over_12000=3,
        ).items():
            self.assertEqual(total[key], value)
        for group, searches, filtered in [
            ("deepseek-harness", 218, 190),
            ("openhands-sdk", 146, 128),
        ]:
            self.assertEqual(
                (c[group]["shell_search_prefix"], c[group]["headtail"]),
                (searches, filtered),
            )

    def test_quotes_and_missing_observations(self):
        steps = [
            {
                "tool_calls": [
                    {
                        "function_name": "bash",
                        "arguments": {"cmd": "rg 'a|head' src"},
                        "tool_call_id": "a",
                    },
                    {
                        "function_name": "shell",
                        "arguments": {"command": "grep foo src | head"},
                        "tool_call_id": "b",
                    },
                    {"function_name": "grep", "arguments": {"pattern": "(red|blue)"}},
                    {
                        "function_name": "bash",
                        "arguments": {"cmd": "cat src | grep pattern"},
                    },
                ],
                "observation": {
                    "results": [
                        {"source_call_id": "a", "content": "x" * 12001},
                        {"source_call_id": "b", "content": "x"},
                        {"source_call_id": "b", "content": "y"},
                    ]
                },
            }
        ]
        c = shapes139.measure(steps)
        self.assertEqual((c["native_grep"], c["native_alternation_or_group"]), (1, 1))
        self.assertEqual(
            (c["shell_search_prefix"], c["headtail"], c["shell_quoted_addition"]),
            (2, 1, 1),
        )
        self.assertEqual((c["joined"], c["output_chars_over_12000"]), (1, 1))

    def test_replay_matrix(self):
        keys = {
            (mode, str(n), layout)
            for mode in ("edit", "review")
            for n in range(6, 9)
            for layout in ("same", "separate")
        }
        for rev, digest, count, answers, volume in [
            (
                138,
                "ffdc7548da0969fda7e2c4fef33c4766303fbc412bce277a7e4af8b42046090a",
                155,
                5,
                4034273,
            ),
            (
                139,
                "c57998c8533224a49949448b82b46c51c3d5ff799490b1cb268c8d6d9ef9013b",
                102,
                12,
                2344550,
            ),
        ]:
            rows = paired88.pinned(f"session{rev}.csv", digest)
            self.assertEqual(len(rows), 12)
            self.assertEqual({(r["mode"], r["pages"], r["layout"]) for r in rows}, keys)
            self.assertEqual(
                sum(r["stop"] == "answer" and r["visible"] == "True" for r in rows),
                answers,
            )
            self.assertEqual(sum(int(r["requests"]) for r in rows), count)
            self.assertEqual(sum(int(r["content_chars"]) for r in rows), volume)

    def test_advice_matrix(self):
        expected = None
        for rev, digest, totals in [
            (
                138,
                "38adb1b8ef7e894d600a17f4744cbc45c2d98bcf4a1c8be863e4cc7deb4f5282",
                [14, 12, 10, 15],
            ),
            (
                139,
                "ba1fbbae51985760732319a711bcb851855b898e05262bd61509d609d2612bd1",
                [24, 0, 0, 23],
            ),
        ]:
            rows = paired88.pinned(f"views{rev}.csv", digest)
            keys = {r["scenario"]: r["expected"] for r in rows}
            self.assertEqual(len(keys), 23)
            if expected is not None:
                self.assertEqual(keys, expected)
            expected = keys
            self.assertEqual(
                [
                    sum(int(r[col]) for r in rows)
                    for col in ("matched", "extra", "missed", "exact")
                ],
                totals,
            )
