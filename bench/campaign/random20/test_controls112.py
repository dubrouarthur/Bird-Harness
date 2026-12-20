import json
import unittest
from pathlib import Path

if __package__:
    from . import calibrate111, controls112, net110, paired88
else:
    import calibrate111
    import controls112
    import net110
    import paired88

HERE = Path(__file__).parent


class Calibration(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE / "controls112.json").read_text())

    def test_schedule(self):
        self.assertEqual(
            calibrate111.TASKS,
            {
                i: r["task"]
                for i, r in paired88.PLAN.items()
                if r["attempt"] == "1" and r["benchmark"] == "deep-swe"
            },
        )

    def test_every_selected_task_has_a_control_pair(self):
        slots = [pair["slot"] for pair in self.data["controls"]]
        self.assertCountEqual(slots, list(calibrate111.TASKS))

    def test_verifier_matches_report(self):
        self.assertIn(
            controls112.measures(self.data), (HERE / "audit110.md").read_text()
        )
        self.assertIn(
            controls112.pair_report(self.data), (HERE / "audit110.md").read_text()
        )

    def test_bad_control_fails(self):
        self.data["controls"][0]["reference"]["p2p_passed"] -= 1
        with self.assertRaises(net110.InvalidEnvironment):
            controls112.measures(self.data)

    def test_swapping_control_fails(self):
        self.data["controls"][0]["empty"] = self.data["controls"][1]["empty"]
        with self.assertRaises(ValueError):
            controls112.measures(self.data)

    def test_policy_change_fails(self):
        self.data["controls"][0]["policy"] = "none"
        with self.assertRaises(ValueError):
            controls112.measures(self.data)

    def test_ab_arm_does_not_replace_first_go_attempt(self):
        self.data["go111"][1]["arm"] = "off"
        with self.assertRaises(ValueError):
            controls112.pair_report(self.data)
        self.assertNotIn(111, paired88.experiments())

    def test_unmatched_arm_fails(self):
        self.data["go111"][0]["slot"] = 39
        with self.assertRaises(ValueError):
            controls112.pair_report(self.data)


class Egress(unittest.TestCase):
    def setUp(self):
        self.ds = {
            "task": {"name": "datacurve/a"},
            "agent": {"network_mode": "no-network"},
            "verifier": {"network_mode": "no-network", "environment_mode": "separate"},
            "environment": {},
        }
        self.tb = {
            "task": {"name": "terminal-bench/b"},
            "agent": {},
            "verifier": {},
            "environment": {"allow_internet": True},
        }

    def test_terminal_uses_web(self):
        self.assertIsNone(net110.task_network("terminal-bench-2.1", self.tb))

    def test_deepswe_local_only(self):
        self.assertEqual(
            net110.task_network("deep-swe", self.ds), {"allow": ["127.0.0.1"]}
        )

    def test_no_unknown_fallback(self):
        for suite, conf in [
            ("deep-swe", self.tb),
            ("terminal-bench-2.1", self.ds),
            ("x", self.tb),
            ("deep-swe", None),
            ("terminal-bench-2.1", {}),
        ]:
            with self.assertRaises(net110.InvalidEnvironment):
                net110.task_network(suite, conf)

    def test_contradictions_rejected(self):
        for key in ["agent", "verifier"]:
            with self.assertRaises(net110.InvalidEnvironment):
                net110.task_network(
                    "terminal-bench-2.1",
                    {**self.tb, key: {"network_mode": "no-network"}},
                )
            with self.assertRaises(net110.InvalidEnvironment):
                net110.task_network("deep-swe", {**self.ds, key: {}})
        for value in (1, "true", None, False):
            with self.assertRaises(net110.InvalidEnvironment):
                net110.task_network(
                    "terminal-bench-2.1",
                    {**self.tb, "environment": {"allow_internet": value}},
                )
        with self.assertRaises(net110.InvalidEnvironment):
            net110.task_network(
                "deep-swe", {**self.ds, "environment": {"allow_internet": True}}
            )
