"""Offline-only checks for H162 and the three-way intersection."""

import json
import unittest
from copy import deepcopy

from ovh159 import ds161
from ovh159 import ds162 as d
from ovh159 import test_ds161 as prior

PILOT, BATCH = d.JOBS


def jobs():
    return {
        job: {
            "arm": arm,
            "slots": list(slots),
            "command_sha256": digest,
            "stage": "RUNNING",
            "lines": [],
        }
        for job, (arm, slots, digest) in d.JOBS.items()
    }


def sample(slot=15, passed=True, stop="answer"):
    lines = prior.sample(slot, passed=passed)
    body = lines[-1].partition(" ")[2]
    grade = json.loads(body)
    finish = json.loads(lines[-3].split(" ", 3)[-1])
    for row in (grade, finish):
        row.update(stop=stop, revision=d.REVISION)
        if stop == "timeout":
            del row["review"]
    grade["v"] = 162
    prefix = [
        "profile162 " + json.dumps(ds161.identity(slot, "bird", d.Trial)),
        f"pinned {slot} True",
        f"activated {slot} bird {d.REVISION}",
        f"port162 {slot} {d.REVISION} single-bash fixture-only",
        *[x.replace("meter161 ", "meter162 ") for x in lines[3:-3]],
    ]
    if stop != "timeout":
        controls = dict.fromkeys(d.CONTROLS, 0)
        controls["review"] = 1
        controls["rejected"] = 1
        prefix.append(f"controls162 {slot} " + json.dumps(controls))
    return prefix + [
        f"finished162 {slot} bird " + json.dumps(finish),
        lines[-2].replace(" 161 ", " 162 "),
        "verdict " + json.dumps(grade),
    ]


class ExperimentalCollector(unittest.TestCase):
    def setUp(self):
        self.data = jobs()
        self.base = prior.job_set()

    def invalid(self, lines):
        data = jobs()
        data[PILOT]["lines"] = lines
        with self.assertRaises(ValueError):
            d.collect(data)

    def test_snapshots(self):
        if not (d.SOURCE.exists() and ds161.SOURCE.exists()):
            self.skipTest("filtered snapshots not present")
        data = d.parse(d.SOURCE.read_bytes())
        self.assertEqual(set(d.collect(data)), {(s, "bird") for s in d.SLOTS})
        self.assertIn("DeepSWE 1.1", d.report(data))

    def test_separate_version_and_fingerprints(self):
        self.invalid(prior.sample())
        for key in ("arm", "command_sha256", "slots"):
            data = jobs()
            data[PILOT][key] = self.base[prior.MINI][key] if key != "slots" else [14]
            with self.assertRaises(ValueError):
                d.collect(data)
        with self.assertRaises(ValueError):
            d.collect({PILOT: self.data[PILOT]})
        with self.assertRaises(ValueError):
            ds161.collect(self.data)
        self.base[prior.BIRD]["lines"] = sample()
        with self.assertRaises(ValueError):
            d.report(self.data, baseline=self.base)

    def test_missing_or_changed_port(self):
        lines = sample()
        self.invalid(lines[:3] + lines[4:])
        self.invalid(lines[:4] + lines[3:])
        self.invalid(lines[:3] + lines[4:5] + lines[3:4] + lines[5:])
        for wrong in ("single-bash other", "double-bash fixture-only"):
            self.invalid(
                lines[:3] + [lines[3].replace("single-bash fixture-only", wrong)]
            )
        self.invalid(lines[:3] + [lines[3].replace(d.REVISION, ds161.REVISION)])
        self.invalid(lines[:4] + [lines[4].replace("meter162", "meter161")])

    def test_controls_binding_and_placement(self):
        lines = sample()
        self.invalid(lines[:-4] + lines[-3:])
        self.invalid(lines[:-3] + lines[-4:])
        self.invalid(lines[:-3] + [lines[4]])
        self.invalid(
            lines[:-4] + [lines[-4].replace("controls162 15 ", "controls162 14 ")]
        )
        for updates in (
            {"cuts": 1},
            {"repeated": 4},
            {"review": 0},
            {"oversized": 2},
            {"removed_extensions": 21},
            {"dropped_groups": 20},
            {"reduced_groups": 21},
            {"extra": 0},
            {"repeated": False},
            {"review": -1},
        ):
            with self.subTest(updates=updates):
                self.invalid(
                    lines[:-4] + [prior.change(lines[-4], **updates)] + lines[-3:]
                )
        self.invalid(lines[:-3] + [prior.change(lines[-3], revision=ds161.REVISION)])
        self.invalid(lines[:-2] + [lines[-2].replace(" 162 ", " 161 ")])
        self.invalid(lines[:-1] + [prior.change(lines[-1], v=161)])

    def test_controller_timeout_without_fabricated_zeroes(self):
        self.data[PILOT]["lines"] = sample(stop="timeout", passed=False)
        row = d.collect(self.data)[15, "bird"]
        self.assertIsNone(row.controls)
        self.assertTrue(row.port)
        self.assertEqual(row.grade["reward"], 0)
        self.assertIn(
            "fin de session pour **0/11", d.report(self.data, baseline=self.base)
        )

    def test_unverified_stop_is_not_a_grade(self):
        lines = sample(stop="unverified", passed=False)
        self.data[PILOT]["lines"] = lines[:-1]
        trial = d.collect(self.data)[15, "bird"]
        self.assertIsNone(trial.grade)
        self.assertIsNotNone(trial.controls)
        self.assertEqual(trial.controls["review"], 1)
        self.data[PILOT]["lines"] = lines
        self.assertEqual(d.collect(self.data)[15, "bird"].grade["reward"], 0)

    def test_three_way_intersection_only(self):
        self.data[PILOT]["lines"] = sample()
        self.data[BATCH]["lines"] = sample(14, False)
        self.base[prior.BIRD]["lines"] = prior.sample(passed=False, n=21)
        self.base[prior.MINI]["lines"] = prior.sample(arm="mini", n=23)
        self.base[prior.BATCH]["lines"] = prior.sample(14)
        confirmed = deepcopy(self.data)
        common = d.crossover(d.collect(self.data), ds161.collect(self.base))
        self.assertEqual(list(common), [15])
        doc = d.report(self.data, baseline=self.base)
        self.assertIn("| Bird H162 | 1/1 | 20 |", doc)
        self.assertIn("| Bird H161 | 0/1 | 21 |", doc)
        self.assertIn("| mini-swe-agent | 1/1 | 23 |", doc)
        self.assertIn("40 appels et 0,001740000 USD", doc)
        self.assertEqual(self.data, confirmed)
        self.base[prior.MINI]["lines"].pop()
        self.assertIn("Aucune tâche", d.report(self.data, baseline=self.base))

    def test_all_slots_and_job_order(self):
        for j, (_, slots, _) in d.JOBS.items():
            self.data[j].update(
                stage="COMPLETED", lines=[line for s in slots for line in sample(s)]
            )
        for j, (arm, slots, _) in ds161.JOBS.items():
            self.base[j].update(
                stage="COMPLETED",
                lines=[line for s in slots for line in prior.sample(s, arm)],
            )
        doc = d.report(self.data, baseline=self.base)
        self.assertIn("trois harnais 11/11", doc)
        self.assertIn("| Bird H162 | 11/11 | 220 |", doc)
        self.data[BATCH]["lines"] = sample(7)
        with self.assertRaises(ValueError):
            d.collect(self.data)


if __name__ == "__main__":
    unittest.main()
