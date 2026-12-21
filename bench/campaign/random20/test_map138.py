"""The complete panel must never turn an absent grade into a displayed miss."""

import unittest
from xml.etree import ElementTree

from random20 import map138, paired88


class Draw(unittest.TestCase):
    def setUp(self):
        self.arms = paired88.experiments()
        self.controls = paired88.pinned("public110.csv", map138.PUBLIC)

    def test_exact_slots_ranks_and_calls(self):
        birds, peers = map138.panel(self.controls, self.arms)
        ranks = [1 + sum(sum(t[1]) > sum(row[1]) for t in peers) for row in birds]
        self.assertEqual(ranks, [25, 23, 25])
        self.assertEqual([sum(row[1]) for row in birds], [1, 4, 1])
        self.assertEqual([row[2] for row in birds], [3061, 3288, 3117])
        self.assertEqual(
            (peers[0][0], sum(peers[0][1]), peers[0][2]), ("openhands-sdk", 10, 1336)
        )
        self.assertEqual(
            [sum(row[1][j] for row in peers) for j in range(11)],
            [16, 12, 4, 5, 16, 13, 12, 17, 5, 19, 21],
        )

    def test_render(self):
        for en in (True, False):
            doc = ElementTree.fromstring(map138.render(en))
            text = list(doc.itertext())
            self.assertIn("Bird H119", text)
            self.assertIn("3288", text)
            self.assertNotIn("Bird H138", text)
            self.assertNotIn("Bird H117", text)
            self.assertEqual(text.count("=25"), 2)
            self.assertTrue(
                any(
                    ("no official rank" if en else "aucun rang officiel") in t
                    for t in text
                )
            )

    def test_wrong_control_identity_or_outcome(self):
        first = self.controls[0]
        for rows in (
            self.controls[1:],
            [*self.controls, first],
            [first | {"solved": str(1 - int(first["solved"]))}, *self.controls[1:]],
        ):
            with self.assertRaises(ValueError):
                map138.panel(rows, self.arms)

    def test_missing_or_unmatched_trial(self):
        special = self.arms[119][3]
        for diff in (
            {"reward": None},
            {"attempt": "2"},
            {"revision": "wrong"},
            {"local_loopback": False},
        ):
            self.arms[119][3] = special | diff
            with self.assertRaises(ValueError):
                map138.panel(self.controls, self.arms)
        del self.arms[119][3]
        with self.assertRaises(ValueError):
            map138.panel(self.controls, self.arms)
