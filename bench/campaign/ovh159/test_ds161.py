"""Offline-only checks. Synthetic receipts never contain task or model text."""

import json
import unittest
from copy import deepcopy

from ovh159 import ds161 as d

BIRD, MINI, BATCH, _ = d.JOBS


def job_set():
    return {
        j: {
            "arm": a,
            "slots": list(slots),
            "command_sha256": pin,
            "stage": "RUNNING",
            "lines": [],
        }
        for j, (a, slots, pin) in d.JOBS.items()
    }


def begin(s=15, arm="bird"):
    return [
        "profile161 " + json.dumps(d.identity(s, arm)),
        f"pinned {s} True",
        f"activated {s} {arm} {d.REVISION}",
    ]


def counts(n):
    return {
        "calls": n,
        "input": 100 * n,
        "output": 10 * n,
        "history": n - 1,
        "proposed": n,
        "groups": 0,
        "reasoning_tokens": 5 * n,
        "with_usage": n,
        "cuts": 0,
        "nonzero": 0,
        "runs": n - 1,
        "nano_est": 43500 * n,
    }


def sample(s=15, arm="bird", passed=True, n=20):
    tail = [
        f"meter161 {s} {arm} " + json.dumps(counts(k))
        for k in (1, *range(20, n + 1, 20))
    ]
    stop = "answer" if arm == "bird" else "Submitted"
    finished = dict(counts(n), **d.BINDING, stop=stop, timeouts=0, seconds=100.5)
    if arm == "bird":
        finished["review"] = 1
    else:
        finished["runs"] += 1
    f2p, p2p = d.TOTALS[s]
    row = dict(
        finished,
        slot=s,
        arm=arm,
        v=161,
        local_loopback=True,
        host_pin_expanded=s == 12,
        patch=32,
        digest="f" * 64,
        dirty=False,
        diff_files=1,
        diff_testlike=0,
        tree_counts={"untracked": 0, "staged": 0, "unstaged": 0},
        f2p_passed=f2p - int(not passed),
        f2p_total=f2p,
        p2p_passed=p2p,
        p2p_total=p2p,
        reward=int(passed),
    )
    return (
        begin(s, arm)
        + tail
        + [
            f"finished161 {s} {arm} " + json.dumps(finished),
            f"patch {s} 161 32 False " + "f" * 64,
            "verdict " + json.dumps(row),
        ]
    )


def change(line, **kw):
    before, _, body = line.partition("{")
    return before + json.dumps(dict(json.loads("{" + body), **kw))


class Collector(unittest.TestCase):
    def setUp(self):
        self.data = job_set()

    def invalid(self, lines):
        data = deepcopy(self.data)
        data[BIRD]["lines"] = lines
        with self.assertRaises(ValueError):
            d.collect(data)

    def test_snapshot_and_report(self):
        if not d.SOURCE.exists():
            self.skipTest("filtered snapshot not present")
        data = d.parse(d.SOURCE.read_bytes())
        self.assertEqual(len(d.collect(data)), 22)
        report = d.report(data)
        self.assertIn("DeepSWE 1.1", report)
        self.assertNotIn("profile161", report)

    def test_scheduling_and_incomplete(self):
        self.data[BIRD]["stage"] = "SCHEDULING"
        rendered = d.report(self.data)
        self.assertNotIn("Consommation observée", rendered)
        self.assertNotIn("Échec", rendered)
        self.data[BIRD].update(stage="RUNNING", lines=sample()[:-1])
        self.assertIn("Vérification en attente", d.report(self.data))
        self.assertIsNone(d.collect(self.data)[15, "bird"].grade)
        self.data[BIRD]["stage"] = "COMPLETED"
        with self.assertRaises(ValueError):
            d.collect(self.data)

    def test_mixed_arms_latest_only(self):
        self.data[BIRD].update(lines=sample(n=21), stage="COMPLETED")
        self.data[MINI]["lines"] = sample(arm="mini", passed=False)[:-2]
        rendered = d.report(self.data)
        self.assertIn("41 appels et 0,001783500 USD", rendered)
        self.assertNotIn("## Essais appariés", rendered)
        self.data[MINI]["lines"] = sample(arm="mini", passed=False)
        self.data[BATCH]["lines"] = sample(14, passed=False)
        rendered = d.report(self.data)
        self.assertIn("| Bird H161 | 1/1 | 21 |", rendered)
        self.assertIn("| mini-swe-agent | 0/1 | 20 |", rendered)
        self.assertIn("61 appels et 0,002653500 USD", rendered)

    def test_all_slots_and_limits(self):
        for j, (arm, slots, _) in d.JOBS.items():
            lines = []
            for slot in slots:
                lines += sample(slot, arm, n=500)
            self.data[j].update(lines=lines, stage="COMPLETED")
        self.assertIn(
            "Verdicts disponibles 22/22 · Paires complètes 11/11", d.report(self.data)
        )

    def test_job_binding_and_unknown_payloads(self):
        for edits in [
            {"arm": "mini"},
            {"slots": [14]},
            {"slots": [15.0]},
            {"command_sha256": "b" * 64},
            {"stage": "OTHER"},
            {"extra": 1},
        ]:
            data = deepcopy(self.data)
            data[BIRD].update(edits)
            with self.assertRaises(ValueError):
                d.collect(data)
        self.invalid(["pinned 15 True"])
        self.invalid(begin() + ["unknown payload"])
        self.invalid(begin() + ["error 15 ValueError arbitrary"])
        self.invalid(begin() + ["error 15 ValueError\n"])
        self.invalid([change(begin()[0], network="open")])
        self.invalid([begin()[0], "pinned 15 False", begin()[2]])
        self.invalid(begin()[:2] + ["activated 15 mini " + d.REVISION])
        self.invalid(sample() + sample())
        self.invalid([begin()[0].replace("{", '{"slot":15,', 1)])
        self.data[BATCH]["lines"] = begin(7)
        with self.assertRaises(ValueError):
            d.collect(self.data)

    def test_meters(self):
        lines = sample()
        self.invalid(lines[:3] + lines[4:])
        self.invalid(lines[:4] + lines[5:])
        self.invalid(lines[:4] + lines[3:])
        self.invalid(lines[:3] + [lines[3].replace("bird", "mini")])
        for updates in [
            {"history": True},
            {"history": 1},
            {"runs": 1},
            {"input": 0},
            {"groups": 1},
            {"reasoning_tokens": 11},
            {"with_usage": 0},
            {"output": -1},
            {"calls": 2},
            {"nano_est": 43501},
            {"extra": 1},
        ]:
            with self.subTest(updates=updates):
                self.invalid(lines[:3] + [change(lines[3], **updates)])
        for updates in [
            {"review": 2},
            {"stop": "Submitted"},
            {"timeouts": 1},
            {"seconds": 0},
            {"output_cap": 123},
            {"model": "other"},
            {"revision": "wrong"},
            {"seconds": float("nan")},
        ]:
            self.invalid(lines[:-3] + [change(lines[-3], **updates)])

    def test_no_grade_on_bad_receipt(self):
        lines = sample()
        for updates in [
            {"arm": "mini"},
            {"reward": True},
            {"host_pin_expanded": True},
            {"local_loopback": False},
            {"digest": "0" * 64},
            {"nano_est": 1},
            {"diff_testlike": 2},
            {"tree_counts": {"untracked": 3, "staged": 0, "unstaged": 0}},
            {"f2p_passed": 136},
            {"f2p_total": 136},
            {"p2p_total": 3135},
            {"apply_failed": True},
            {"extra": "hidden"},
        ]:
            with self.subTest(updates=updates):
                self.invalid(lines[:-1] + [change(lines[-1], **updates)])
        self.invalid(lines[:-2] + lines[-1:])
        self.invalid(lines[:-2] + ["patch 15 161 0 False " + "f" * 64])
        self.invalid(lines[:-2] + ["patch 15 161 32 False " + d.EMPTY])
        self.invalid(
            lines[:-2]
            + [
                "patch 15 161 0 False " + d.EMPTY,
                change(lines[-1], patch=0, digest=d.EMPTY, diff_files=0),
            ]
        )

    def test_interruption_and_terminal_checkpoint(self):
        lines = sample()[:4] + ["meter161 15 bird " + json.dumps(counts(12))]
        self.data[BIRD].update(
            lines=lines + ["cost_or_provider_stop 15"], stage="ERROR"
        )
        trial = d.collect(self.data)[15, "bird"]
        self.assertEqual(trial.latest["calls"], 12)
        self.assertIsNone(trial.grade)
        self.invalid(lines + sample()[4:])
        self.invalid(lines + ["cost_or_provider_stop 14"])
        for events in [
            begin()[:2] + ["provider_unavailable 503"],
            begin() + ["provider_stop 15 bird 429"],
            begin(),
        ]:
            self.data[BIRD]["lines"] = events + ["cost_or_provider_stop 15"]
            self.assertIsNone(d.collect(self.data)[15, "bird"].grade)
        self.invalid(begin() + ["provider_stop 15 bird 200"])

    def test_failed_worker_then_next_trial(self):
        errors = begin(14) + [
            "ungraded-worker 14 161 project_run TimeoutError 2.0",
            "error 14 TimeoutError",
        ]
        self.data[BATCH]["lines"] = errors + sample(7)
        rows = d.collect(self.data)
        self.assertIsNone(rows[14, "bird"].grade)
        self.assertEqual(rows[7, "bird"].grade["reward"], 1)
        self.data[BATCH]["lines"] += ["invalid_trials 14"]
        with self.assertRaises(ValueError):
            d.collect(self.data)

    def test_failure_summary(self):
        self.data[BIRD].update(
            stage="ERROR", lines=begin() + ["error 15 Incident", "invalid_trials 15"]
        )
        self.assertIsNone(d.collect(self.data)[15, "bird"].grade)
        self.invalid(begin() + ["error 15 Incident", "invalid_trials 14"])
        self.invalid(begin() + ["error 15 Incident"] + sample()[3:])


if __name__ == "__main__":
    unittest.main()
