import csv
import unittest
from collections import Counter
from pathlib import Path

try:
    from . import compare110, net110, pins110, wire111
except ImportError:
    import compare110
    import net110
    import pins110
    import wire111

HERE = Path(__file__).parent


class Controls(unittest.TestCase):
    def test_matched_public_totals(self):
        report = compare110.measure()
        self.assertIn(report, (HERE / "audit110.md").read_text())
        self.assertEqual(len(report.splitlines()), 29)
        self.assertEqual(
            len(
                list(csv.DictReader((HERE / "public110.csv").read_text().splitlines()))
            ),
            275,
        )

    def test_two_independent_passes_and_a_failed_repeat(self):
        rows = compare110.p.experiments()[107]
        for i in [15, 19]:
            self.assertEqual(rows[i]["reward"], 1)
        self.assertEqual(rows[15]["f2p_passed"], 137)
        self.assertEqual(rows[15]["p2p_passed"], 3134)
        self.assertEqual(rows[39]["reward"], 0)
        self.assertEqual(rows[39]["f2p_passed"], 19)
        self.assertEqual(rows[39]["task"], rows[19]["task"])
        self.assertEqual(rows[7]["counters"]["stop_idle"], 1)
        self.assertEqual(rows[7]["patch"], 0)
        self.assertTrue(rows[7]["dirty"])

    def test_pins(self):
        ((url, short, image),) = pins110.PINS
        sha = pins110.PINS[(url, short, image)]
        cfg = {
            "metadata": {"base_commit_hash": short, "repository_url": url},
            "environment": {"docker_image": image},
        }
        state = [sha, "develop"]
        self.assertEqual(
            pins110.pinned_defaults(cfg, state),
            {"snapshot_default_oid": sha, "snapshot_default_ref": "develop"},
        )
        for bad in (
            [sha[:-1] + "1", "develop"],
            state + ["origin"],
            [sha, ""],
            [short, "develop"],
        ):
            self.assertFalse(pins110.pinned_defaults(cfg, bad))
        for bad in (
            dict(cfg, environment={}),
            dict(cfg, metadata=dict(cfg["metadata"], repository_url="x")),
        ):
            self.assertFalse(pins110.pinned_defaults(bad, state))
        self.assertTrue(
            pins110.pinned_defaults({"metadata": {"base_commit_hash": sha}}, state)
        )

    def test_prior_non_delivery(self):
        p = compare110.p
        prior = {**p.group(p.read())[0], **p.experiments()}
        empty = [
            r
            for v, arm in prior.items()
            for r in arm.values()
            if v <= 102 and r["benchmark"] == "deep-swe" and not r["patch"]
        ]
        self.assertEqual(
            Counter(r["stop"] for r in empty),
            Counter(no_progress=28, answer=9, empty_output=3),
        )

    def test_diagnostic_counts(self):
        rows = list(csv.DictReader((HERE / "anchor110.csv").read_text().splitlines()))
        self.assertEqual(
            [
                sum(int(r[k]) for r in rows)
                for k in ("n", "top1_before", "top1_after", "plus", "minus")
            ],
            [600, 390, 600, 210, 0],
        )

    def test_provider_telemetry(self):
        msg = {"role": "assistant", "content": "done", "reasoning": "fake"}
        d = {
            "model": wire111.MODEL.split(":")[0],
            "choices": [{"message": msg, "finish_reason": "stop"}],
            "usage": {
                "prompt_tokens": 507,
                "completion_tokens": 43,
                "validated_calls": {},
                "cached_tokens": True,
            },
        }
        self.assertEqual(
            wire111.response(d)["usage"],
            {"prompt_tokens": 507, "completion_tokens": 43},
        )
        self.assertNotIn("reasoning", wire111.response(d)["choices"][0]["message"])
        stats = Counter()
        route = {
            "model": wire111.MODEL,
            "reasoning_effort": "high",
            "messages": [{"role": "user", "content": "x"}],
        }
        wire111.observe(stats, route)
        self.assertFalse(stats)
        with self.assertRaises(ValueError):
            wire111.observe(stats, dict(route, model="changed"))

    def test_isolation_preflight(self):
        self.assertEqual(net110.offline_policy(), {"allow": ["127.0.0.1"]})
        a = {
            "reward": 0,
            "f2p_passed": 0,
            "f2p_total": 47,
            "p2p_passed": 13,
            "p2p_total": 13,
        }
        b = dict(a, reward=1, f2p_passed=47)
        self.assertEqual(net110.validate_controls(a, b), (47, 13))
        for bad in [
            dict(a, p2p_passed=8),
            dict(a, reward=1),
            {},
            dict(a, apply_failed=True),
            dict(a, reward=False),
        ]:
            with self.assertRaises(net110.InvalidEnvironment):
                net110.validate_controls(bad, b)
        for bad in [
            a,
            dict(b, p2p_passed=8),
            dict(b, f2p_passed=46),
            dict(b, f2p_total=48),
        ]:
            with self.assertRaises(net110.InvalidEnvironment):
                net110.validate_controls(a, bad)

    def test_first_attempt_filter_is_symmetric(self):
        p = compare110.p
        slots = [
            i
            for i in p.experiments()[107]
            if i in compare110.audit99.SLOTS and i not in (12, 18)
        ]
        data = compare110.measure()
        for h in p.REFERENCE:
            self.assertIn(
                f"| {h} | {sum(p.REFERENCE[h][i] for i in slots)}/{len(slots)} |", data
            )
        for key in ["Bird 86", "Bird 107"]:
            self.assertIn("| " + key + " |", data)

    def test_python_108(self):
        r = compare110.p.experiments()[108][17]
        self.assertEqual((r["reward"], r["f2p_passed"], r["p2p_passed"]), (1, 72, 1286))
