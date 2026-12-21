"""Only synthetic host counters and published suite sizes, without network or grading."""

import json
import unittest

from random20 import collect159 as pilot

RUN = {
    "revision": "a" * 40,
    "jobs": {"33d": "a" * 24, "33f": "b" * 24},
    "command_sha256": {"33d": "1" * 64, "33f": "2" * 64},
}
SIZES = {
    r["slot"]: (r["f2p_total"], r["p2p_total"])
    for r in pilot._history()
    if r["v"] == 119 and r["slot"] in pilot.SLOTS
}


def packet(lines, alias="33d"):
    return {
        "profile_job": RUN["jobs"][alias],
        "command_sha256": RUN["command_sha256"][alias],
        "lines": lines,
    }


def events(i, *, win=True, nano=99, **counters):
    header = pilot.base.profile(i, campaign=pilot.campaign(RUN))
    finished = {
        "slot": i,
        "v": 159,
        "elapsed": 2.1,
        "calls": 4,
        "input": 321,
        "output": 147,
        "nano": nano,
        "counters": {
            "runs_refused": 1,
            "refused_repeat": 1,
            "core159": 1,
            "turn_errors": 2,
            "stop_command_failure": 1,
            "gap_git": 1,
            "behavior_sent": 1,
            "unknown_key": 1,
            **counters,
        },
        "unknown_value": "discard",
    }
    f2p, p2p = SIZES[i]
    verdict = dict(
        finished,
        local_loopback=True,
        host_pin_expanded=i == 12,
        reward=int(win),
        f2p_total=f2p,
        p2p_total=p2p,
        f2p_passed=f2p - int(not win),
        p2p_passed=p2p,
        digest="4" * 64,
        patch=43,
        dirty=False,
    )
    post = {
        "total": f2p + p2p,
        "nonpassing": int(not win),
        "classes": {} if win else {"assertion": 1},
    }
    return [
        "profile159 " + json.dumps(header),
        f"pinned {i} True",
        f"controller159 {i} True",
        f"meter {i} 159 1 12",
        "finished " + json.dumps(finished),
        f"patch {i} 159 43 False " + "4" * 64,
        f"postgrade {i} " + json.dumps(post),
        "verdict " + json.dumps(verdict),
    ]


def collect(lines, prior=None):
    return pilot.collect({"33d": packet(lines)}, prior or [], RUN)


class OfflineDeepSWE(unittest.TestCase):
    def test_full_panel_and_reimport(self):
        data = {
            a: packet([line for i in slots for line in events(i, win=i != 3)], a)
            for a, slots in pilot.GROUPS.items()
        }
        rows, audit = pilot.collect(data, [], RUN)
        self.assertEqual(len(rows), 11)
        self.assertEqual(sum(r["reward"] for r in rows), 10)
        self.assertTrue(all(r["local_loopback"] and r["v"] == 159 for r in rows))
        self.assertEqual([r["slot"] for r in rows if r["host_pin_expanded"]], [12])
        self.assertEqual(audit["graded_slots"], sorted(pilot.SLOTS))
        self.assertEqual(audit["no_profile"], [])
        self.assertEqual(audit["graded_nano"], 11 * 99)
        self.assertEqual(rows[0]["postgrade_classes"], {"assertion": 1})
        for key in (
            "core159",
            "turn_errors",
            "stop_command_failure",
            "gap_git",
            "behavior_sent",
        ):
            self.assertIn(key, rows[0]["counters"])
        self.assertNotIn("unknown", json.dumps(rows))
        self.assertNotIn("discard", json.dumps(rows))
        self.assertEqual(pilot.collect(data, rows, RUN)[0], [])

    def test_pending_partial_and_tail(self):
        none, empty = pilot.collect({}, [], RUN)
        self.assertEqual(none, [])
        self.assertEqual(len(empty["no_profile"]), 11)
        data = (
            events(15)
            + events(7)[:-1]
            + events(9)[:4]
            + events(12)[:1]
            + ["pinned 12 False"]
        )
        old, audit = collect(data)
        self.assertEqual(audit["graded_slots"], [15])
        self.assertEqual(
            [r["source"] for r in audit["ungraded"]],
            ["finished", "meter", "pin_failed"],
        )
        self.assertEqual(audit["ungraded_observed_nano"], 99 + 12)
        self.assertNotIn("reward", json.dumps(audit["ungraded"]))
        extra, audit = collect(events(7), old)
        self.assertEqual(audit["graded_slots"], [7, 15])
        self.assertEqual(audit["new_slots"], [7])
        self.assertEqual(audit["graded_nano"], 198)
        self.assertEqual(len(extra), 1)
        self.assertEqual(collect(events(15)[:4], old)[1]["ungraded_observed_nano"], 0)

    def test_incident_after_meter_is_no_grade(self):
        incident = {
            "slot": 15,
            "v": 159,
            "revision": RUN["revision"],
            "profile_job": RUN["jobs"]["33d"],
            "calls": 10,
            "nano": 510,
            "input": 310,
            "output": 43,
            "reason": "unexpected_stop",
        }
        prefix = events(15)[:4]
        delta, audit = collect(
            prefix + ["incident159 " + json.dumps(incident)] + events(7)
        )
        self.assertEqual([d["slot"] for d in delta], [7])
        self.assertEqual(audit["ungraded_observed_nano"], 510)
        self.assertNotIn("reward", audit["ungraded"][0])
        for change in (
            {"profile_job": "b" * 24},
            {"nano": 1},
            {"reward": 0},
            {"v": 147},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                collect(prefix + ["incident159 " + json.dumps({**incident, **change})])

    def test_manifest_and_job_binding(self):
        for change in (
            {"revision": pilot.base.ledger.PILOTS[147]},
            {"revision": "1a"},
            {"jobs": {"33d": "a" * 24, "33f": "a" * 24}},
            {"jobs": {**RUN["jobs"], "33f": pilot.base.JOBS["33f"][0]}},
            {"command_sha256": {"33d": "1" * 64}},
            {"jobs": {**RUN["jobs"], "343": "c" * 24}},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                pilot.collect({}, [], {**RUN, **change})
        for change in (
            {"profile_job": "b" * 24},
            {"command_sha256": "2" * 64},
            {"extra": 0},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                pilot.collect({"33d": {**packet(events(15)), **change}}, [], RUN)
        with self.assertRaises(ValueError):
            pilot.collect({"343": packet([])}, [], RUN)

    def test_order_identity_and_grade_corruption(self):
        rows = events(15)
        for lines in (
            events(14),
            rows * 2,
            events(7) + rows,
            rows[1:],
            rows + rows[-1:],
            rows[:5] + rows[6:7] + rows[5:6] + rows[7:],
            [line.replace("profile159", "profile147") for line in rows],
            [line.replace("loopback", "online") for line in rows],
            [line.replace("meter 15 159", "meter 15 147") for line in rows],
            [line.replace("postgrade 15", "postgrade 7") for line in rows],
            [line.replace('"nonpassing": 0', '"nonpassing": 1') for line in rows],
            [line.replace('"revision": "a', '"revision": "b') for line in rows],
            [
                line.replace('"host_pin_expanded": false', '"host_pin_expanded": true')
                for line in rows
            ],
            [line.replace('"dirty": false', '"dirty": true') for line in rows],
            [
                line.replace('"refused_repeat": 1', '"refused_repeat": 3')
                for line in rows
            ],
            [line.replace('"turn_errors": 2', '"turn_errors": true') for line in rows],
        ):
            with self.assertRaises(ValueError):
                collect(lines)

    def test_controller_required(self):
        for bad in (
            events(15, core159=0),
            [x for x in events(15) if not x.startswith("controller159")],
            [
                x.replace("controller159 15 True", "controller159 15 False")
                for x in events(15)
            ],
        ):
            with self.assertRaisesRegex(ValueError, "controller"):
                collect(bad)

    def test_missing_postgrade_does_not_synthesize_classifications(self):
        lines = [x for x in events(15, win=False) if not x.startswith("postgrade")]
        row = collect(lines)[0][0]
        self.assertEqual(row["reward"], 0)
        self.assertNotIn("postgrade_classes", row)
        with self.assertRaisesRegex(ValueError, "changed test suite"):
            collect([x.replace('"f2p_total": 137', '"f2p_total": 138') for x in lines])

    def test_prior_conflict_and_cumulative_cap(self):
        prior, _ = collect(events(15, nano=1_000_000_000))
        for invalid in (
            prior * 2,
            [{**prior[0], "profile_job": "b" * 24}],
            [{**prior[0], "revision": "d" * 40}],
        ):
            with self.assertRaises(ValueError):
                collect([], invalid)
        with self.assertRaisesRegex(ValueError, "grade conflict"):
            collect(events(15), prior)
        with self.assertRaisesRegex(ValueError, "job cap"):
            collect(events(7, nano=900_000_000)[:-1], prior)
