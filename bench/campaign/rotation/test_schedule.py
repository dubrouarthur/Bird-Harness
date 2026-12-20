"""A rotating cohort cannot change a prior task, reassign a missing trial or drop a tail."""

import csv
import hashlib
import unittest
from collections import Counter
from unittest.mock import Mock

from random20 import draw
from random40 import expansion
from rotation import schedule


def load(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class RotationTests(unittest.TestCase):
    def test_exact_registration(self):
        schedule.verify()
        checksum = hashlib.sha256(schedule.FILE.read_bytes()).hexdigest()
        self.assertEqual(
            checksum, "77317490dcabd8c8aaf7b818623f76971faa365d978e8f6c2c6a0a6c505b387d"
        )
        initial = [
            r
            for r in load(expansion.HERE / "schedule.csv")
            if r["benchmark"] == "deep-swe"
        ]
        first = [r for r in load(schedule.FILE) if r["stage"] == "1"]
        self.assertEqual(len(first), 66)
        self.assertEqual(
            [(r["task"], r["attempt"]) for r in first],
            [(r["task"], r["attempt"]) for r in initial],
        )

    def test_full_rotation_and_attempts(self):
        tasks = {task for suite, task in draw.inventory() if suite == "deep-swe"}
        anchors = {
            r["task"]
            for r in load(draw.HERE / "schedule.csv")
            if r["benchmark"] == "deep-swe"
        }
        self.assertEqual(len(anchors), 11)
        rows = load(schedule.FILE)
        self.assertEqual(len(rows), 555)
        seen = anchors.copy()
        for stage, width in enumerate((11, 13, 13, 12, 12, 12, 12, 12), 1):
            block = [r for r in rows if r["stage"] == str(stage)]
            fixed = {r["task"] for r in block if r["cohort"] == "fixed"}
            fresh = {r["task"] for r in block if r["cohort"] == "rotating"}
            self.assertEqual(fixed, anchors)
            self.assertEqual(len(fresh), width)
            self.assertFalse(seen & fresh)
            seen.update(fresh)
            self.assertEqual(
                Counter((r["task"], r["attempt"]) for r in block),
                Counter(
                    (name, attempt)
                    for name in anchors | fresh
                    for attempt in ("1", "2", "3")
                ),
            )
        self.assertEqual(len(seen), 108)
        self.assertEqual(seen, tasks)

    def test_input_order_does_not_change_selection(self):
        tasks = draw.inventory()
        self.assertEqual(schedule.groups(tasks), schedule.groups(tasks[::-1]))
        with self.assertRaises(ValueError):
            schedule.groups(tasks[:-1] + [tasks[0]])

    def test_reject_modified_cohort(self):
        altered = Mock()
        altered.read_bytes.return_value = schedule.FILE.read_bytes().replace(
            b"fixed", b"rotating", 1
        )
        with self.assertRaises(ValueError):
            schedule.verify(altered)
