"""Audit the recorded Git replay. Run profile140.py --gate on the candidate."""

import csv
from pathlib import Path
from unittest import TestCase

if __package__:
    from . import profile140 as sim
else:
    import profile140 as sim


class Profiles(TestCase):
    def setUp(self):
        self.arms = {v: [] for v in (138, 139, 140)}
        rows = csv.DictReader(
            Path(__file__).with_name("profile140.csv").read_text().splitlines()
        )
        self.assertEqual(rows.fieldnames, ["arm", *sim.HEADER])
        for r in rows:
            arm = int(r.pop("arm"))
            self.arms[arm].append(
                {
                    k: value if k in ("profile", "layout", "status") else int(value)
                    for k, value in r.items()
                }
            )

    def test_wire_pairing(self):
        msg = {"role": "assistant", "tool_calls": [{"id": "a"}, {"id": "b"}]}
        a = {"role": "tool", "tool_call_id": "a"}
        b = {"role": "tool", "tool_call_id": "b"}
        sim.check_pairs([msg, a, b])
        for sequence in ([msg, a], [msg, b, a], [a, b], [msg, a, a], [msg, a, msg, b]):
            with self.subTest(sequence=sequence), self.assertRaises(AssertionError):
                sim.check_pairs(sequence)

    def test_profiles(self):
        expected = {
            "named-long": [(54, 42, 0)] * 3,
            "named-small": [(75, 37, 3), (75, 37, 3), (54, 42, 0)],
            "unnamed-long": [(64, 37, 1), (54, 42, 0), (54, 42, 0)],
            "named-long+118": [(51, 8, 0)] * 3,
            "named-long+119": [(53, 6, 0), (53, 6, 0), (51, 8, 0)],
        }
        for arm, records in self.arms.items():
            self.assertEqual(len(records), 20)
            self.assertEqual(
                [(r["profile"], r["pages"], r["layout"]) for r in records],
                [(r["profile"], r["pages"], r["layout"]) for r in self.arms[140]],
            )
            for profile, totals in expected.items():
                sample = [r for r in records if r["profile"] == profile]
                self.assertEqual(
                    (
                        sum(r["model_requests"] for r in sample),
                        sum(r["first_visible"] for r in sample),
                        sum(r["status"] == "no_progress" for r in sample),
                    ),
                    totals[arm - 138],
                )
                for r in sample:
                    self.assertEqual(r["full"], 0)
                    self.assertEqual(r["offered"], int(profile != "unnamed-long"))
                    if "+" in profile:
                        self.assertEqual(r["micro"], int(profile.endswith("119")))
                        self.assertEqual(r["last_visible"], 8)
                        self.assertGreater(r["peak_content_chars"], 1_500_000)

    def test_gate_checks_identity_and_pressure(self):
        ok = self.arms[140]
        sim.check_gate(ok)
        for records in [self.arms[138], self.arms[139], ok[:-1], ok + ok[:1]]:
            with self.assertRaises(ValueError):
                sim.check_gate(records)
        for key, bad in (
            ("micro", 0),
            ("first_visible", 6),
            ("model_requests", 53),
            ("offered", 0),
            ("peak_content_chars", 0),
            ("status", "no_progress"),
        ):
            with self.subTest(field=key), self.assertRaises(ValueError):
                sim.check_gate([*ok[:-1], {**ok[-1], key: bad}])
