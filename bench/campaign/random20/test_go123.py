"""The counts are tool proposals, not successful command executions."""

import unittest

from random20 import go123 as g
from random20 import study121 as study
from random20.test_study121 import step


class GoShapes(unittest.TestCase):
    def test_controlled_panel(self):
        old = study.load()
        panel = {r["sha256"]: r for r in old if r["slot"] in (14, 19)}
        pinned = study.p.pinned(
            "go123.csv",
            "6681ffe4fa563975bc769c900b7bc8706cccb8107f7d68807f1d33e839dab5ca",
        )
        self.assertEqual(len(pinned), 72)
        self.assertEqual({r["sha256"] for r in pinned}, set(panel))
        self.assertTrue(set(g.FIELDS).isdisjoint(old[0]))
        for row in pinned:
            self.assertEqual(
                sum(int(row[k]) for k in ("ok_footer", "failed", "other", "unknown")),
                int(row["n_go"]),
            )
        for slot, counts in (
            (14, [582, 354, 543, 491, 115, 7, 0, 0]),
            (19, [298, 205, 259, 242, 66, 2, 0, 0]),
        ):
            rows = [r for r in pinned if panel[r["sha256"]]["slot"] == slot]
            self.assertEqual(len(rows), 36)
            self.assertEqual(
                [
                    sum(int(r[k]) for r in rows)
                    for k in (
                        "n_go",
                        "focus",
                        "piped",
                        "has_dir",
                        "tail_possible",
                        "display",
                        "exact",
                        "verbose",
                    )
                ],
                counts,
            )

    def test_negative_footer_wins(self):
        c = g.count(
            [
                step(
                    (
                        "bash",
                        {"command": "cd sub && go test -v ./... | tail -10"},
                        "ok\tlib\t0.002s\nFAIL\n",
                    )
                )
            ]
        )
        self.assertEqual(
            (c["failed"], c["ok_footer"], c["display"], c["tail_possible"]),
            (1, 0, 0, 1),
        )

    def test_shape_does_not_imply_pass(self):
        c = g.count([step(("bash", {"command": "go test -v -run TestX"}, ""))])
        self.assertEqual((c["exact"], c["unknown"], c["ok_footer"]), (1, 1, 0))
        self.assertNotIn("TestX", repr(c))
