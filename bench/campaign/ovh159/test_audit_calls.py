"""Reproduce the two frozen comparisons without model, trace or network access."""

import unittest

from ovh159 import audit_calls as a


class AuditCalls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bird, cls.hub = a.load()

    def test_inclusive_phases(self):
        self.assertEqual(a.phases(1, 1, 1), (0, 1, 0))
        self.assertEqual(a.phases(9, 3, 5), (2, 3, 4))
        for bad in ((5, 0, 2), (5, 2, 1), (5, 2, 6)):
            with self.assertRaises(ValueError):
                a.phases(*bad)

    def test_requests_are_not_actions_or_tool_turns(self):
        row = {
            "v": 159,
            "slot": 14,
            "calls": 9,
            "first_write_request": 5,
            "last_write_ok": 5,
            "first_test_command": 7,
            "last_test_command": 7,
            "tools": {"native_batches": 6},
            "reward": 0,
        }
        line = "flow159 14 b.rr.d.f.A.w.e.U.-"
        r = a.bird(line, row)
        self.assertEqual((r["turns"], r["actions"], r["tool_error"]), (6, 7, 1))
        self.assertEqual((r["rejected"], r["refused"], r["no_action"]), (1, 1, 1))
        self.assertEqual(r["first_suite"], 5)
        self.assertIsNone(r["first_native_write"])
        self.assertEqual(r["request_phases"], (4, 1, 4))
        self.assertEqual(a.vector(r), (9, 3, 2, 1, 3))
        self.assertEqual(r["through_changes"], (2, 4, 0))
        for bad in (
            line[:-2],
            line.replace("14", "15"),
            line.replace("A", "a"),
            line.replace("rr", "r?"),
            line.replace(".e.", ".r."),
        ):
            with self.assertRaises(ValueError):
                a.bird(bad, row)

    def test_frozen_inputs(self):
        raw = (a.HERE / "actions.json").read_bytes()
        rows = [
            r
            for r in a.collect159.base.parse((a.HERE / "receipts.json").read_bytes())
            if r["slot"] in a.SLOTS
        ]
        for data, grades in (
            (raw.replace(b".A.", b".W.", 1), rows),
            (raw, rows[:1]),
            (raw, rows + rows),
            (raw, [dict(rows[0], calls=222), rows[1]]),
        ):
            with self.assertRaises(ValueError):
                a.snapshot(data, grades)
        self.assertEqual(a.snapshot(raw, rows + [{"slot": 3}]), self.bird)
        rows = [r for r in a.public_replay.panel() if r["slot"] in a.SLOTS]
        for sample in (
            rows[1:],
            rows + rows[:1],
            [dict(rows[0], calls=1), *rows[1:]],
            [dict(rows[0], sha256=rows[1]["sha256"]), *rows[1:]],
        ):
            with self.assertRaises(ValueError):
                a.public(sample)

    def test_frozen_bird_clocks(self):
        for slot, vector, actions, first_write, test, before, revised, through in (
            (14, (118, 8, 31, 47, 32), 111, 42, 68, 17, 3, (31, 65, 14)),
            (15, (255, 7, 76, 132, 40), 256, 197, 198, 24, 11, (76, 172, 0)),
        ):
            r = self.bird[slot]
            self.assertEqual(a.vector(r), vector)
            self.assertEqual(
                (r["actions"], r["first_native_write"]), (actions, first_write)
            )
            self.assertEqual(
                (r["first_suite"], r["edits_before_suite"]), (test, before)
            )
            self.assertEqual(
                (r["revised_after"], r["through_changes"]), (revised, through)
            )
            self.assertEqual(r["calls"] - r["turns"], r["rejected"] + r["no_action"])
            self.assertEqual(r["p2p_passed"], r["p2p_total"])
            self.assertFalse(r["reward"])
            self.assertLess(r["f2p_passed"], r["f2p_total"])

    def test_signed_gaps_keep_the_same_attempt(self):
        self.assertEqual(len(self.hub), 12)
        for slot, name, delta, wins in (
            (14, "mini-swe-agent", (8, 8, 5, -14, 9), 0),
            (14, "openhands-sdk", (-61, 5, -41, -43, 18), 2),
            (15, "mini-swe-agent", (206, 7, 64, 103, 32), 2),
            (15, "openhands-sdk", (185, 7, 61, 85, 32), 2),
        ):
            refs = [self.hub[slot, name, i] for i in (1, 2, 3)]
            self.assertEqual(sum(r["passed"] for r in refs), wins)
            vectors = a.vector(self.bird[slot]), a.vector(refs[0])
            self.assertEqual(tuple(x - y for x, y in zip(*vectors, strict=True)), delta)
            self.assertEqual(delta[0], sum(delta[1:]))
        self.assertTrue(self.hub[14, "openhands-sdk", 2]["green_after_last"])
        self.assertFalse(self.hub[14, "openhands-sdk", 2]["local_failed_last"])
        self.assertTrue(self.hub[14, "openhands-sdk", 3]["local_failed_last"])

    def test_published_tables(self):
        text = (a.HERE / "calls.md").read_text()
        for table in a.tables(self.bird, self.hub):
            self.assertEqual(text.count(table), 1)
        for r in self.bird.values():
            for kind in ("p2p", "f2p"):
                ratio = f"{r[kind + '_passed']:,}/{r[kind + '_total']:,}".replace(
                    ",", " "
                )
                self.assertIn(ratio, text)


if __name__ == "__main__":
    unittest.main()
