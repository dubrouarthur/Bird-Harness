"""Synthetic event fixtures and offline checks on the two published Pearl jobs."""

import json
import unittest
from copy import deepcopy

from ovh159 import provider_check as p


def wire(event, values):
    return event + " " + json.dumps(values)


def change(line, **updates):
    left, right = line.split("{", 1)
    data = p.parse("{" + right)
    return left + json.dumps(dict(data, **updates))


def trial(doc, kind, slot, complete=True, empty=False):
    """Use a real initial checkpoint and fictional subsequent counters."""
    if slot == 15:
        lines = doc[kind]["events"][2:7]
    else:
        lines = [
            f"workspace {kind} 14",
            f"pinned_peer {kind} 14 True",
            f"verified_native {kind} 14 mock_turn_complete",
        ]
        for line in doc[kind]["events"][5:7]:
            lines.append(change(line, slot=14).replace(" 15 ", " 14 ", 1))
    mark = p.parse(lines[-1].split(" ", 3)[3])
    finish = dict(
        mark,
        calls=21,
        input=mark["input"] + 100,
        output=mark["output"] + 10,
        nano=mark["nano"] + 99,
        elapsed=4.5,
        stop="answer",
    )
    n, m = (137, 3134) if slot == 15 else (2, 214)
    digest, size = (p.EMPTY, 0) if empty else ("a" * 64, 250)
    profile = {
        "total": n + m,
        "nonpassing": int(not complete),
        "classes": {} if complete else {"other": 1},
        "ids": [] if complete else ["f" * 14],
    }
    grade = dict(
        finish,
        patch=size,
        digest=digest,
        dirty=False,
        f2p_total=n,
        p2p_total=m,
        f2p_passed=n - int(not complete),
        p2p_passed=m,
        reward=int(complete),
    )
    return lines + [
        wire("peer_finished", finish),
        f"peer_patch {kind} {slot} {size} False {digest}",
        wire(f"postgrade {slot}", profile),
        wire("peer_verdict", grade),
    ]


class ProviderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = p.parse(p.SOURCE.read_bytes())
        cls.local, cls.early, cls.peers, cls.public = p.validate(cls.doc)
        cls.header = cls.doc["mini"]["events"][:2]
        cls.first = trial(cls.doc, "mini", 15)
        cls.second = trial(cls.doc, "mini", 14, complete=False, empty=True)

    def verify(self, lines):
        return p.peer(
            "mini", dict(self.doc["mini"], events=self.header + lines), self.local
        )

    def test_exact_published_first_twenty(self):
        for row, expected in [
            (self.early[15], (308834, 1616, 24742, 3901328, 17, 3, 20)),
            (self.early[14], (319040, 1793, 32028, 3396524, 17, 1, 18)),
            (
                self.peers["mini"][15]["first20"],
                (367885, 19404, 38867, 8379288, 20, 9, 29),
            ),
            (
                self.peers["mini"][14]["first20"],
                (330551, 4039, 29113, 3967180, 20, 0, 20),
            ),
            (
                self.peers["oh"][15]["first20"],
                (528411, 28980, 53968, 12520360, 20, 0, 20),
            ),
        ]:
            self.assertEqual(row["calls"], 20)
            keys = (
                "input",
                "output",
                "maxctx",
                "nano",
                "tool_turns",
                "groups",
                "actions",
            )
            self.assertEqual(tuple(row[k] for k in keys), expected)
        self.assertEqual([self.local[i]["calls"] for i in p.SLOTS], [255, 118])
        self.assertEqual(sum(r["reward"] for r in self.local.values()), 0)
        self.assertEqual(len(self.public), 12)

    def test_partial_never_becomes_a_grade(self):
        for i in range(len(self.first)):
            result = self.verify(self.first[:i])
            self.assertNotIn("grade", result[15])
            self.assertNotIn("grade", result[14])
        result = self.verify(self.first + self.second[:-1])
        self.assertEqual(result[15]["grade"]["reward"], 1)
        self.assertNotIn("grade", result[14])
        self.assertTrue(result[14]["verified"])
        self.assertEqual(result[14]["latest"]["calls"], 21)
        with_incident = self.verify(
            self.first
            + self.second[:-1]
            + ["peer_incomplete runtime [('<module>', 510), ('test_native', 420)]"]
        )
        self.assertEqual(result, with_incident)
        done = self.verify(self.first + self.second + ["peer_done mini"])
        self.assertEqual([done[s]["grade"]["reward"] for s in p.SLOTS], [1, 0])
        self.assertEqual(done[14]["grade"]["digest"], p.EMPTY)

    def test_job_profile_and_event_order(self):
        for field in ("job", "command_sha256"):
            job = dict(self.doc["mini"], **{field: self.doc["oh"][field]})
            with self.assertRaises(ValueError):
                p.peer("mini", job, self.local)
        for i in (0, 1, 2, 3, 4, 5, 6):
            with self.assertRaises(ValueError):
                self.verify(self.first[:i] + self.first[i + 1 :])
        for lines in (
            self.second,
            self.first * 2,
            self.first + ["peer_done mini"],
            self.first + self.second + ["peer_done mini"] * 2,
        ):
            with self.assertRaises(ValueError):
                self.verify(lines)
        bad = deepcopy(self.doc["bird"])
        bad[0]["meter"] = bad[1]["meter"]
        with self.assertRaises(ValueError):
            p.bird20(bad, self.local)
        with self.assertRaises(ValueError):
            p.parse('{"calls": 1, "calls": 2}')

    def test_incident_and_exit_status(self):
        incomplete = ["peer_incomplete runtime [('<module>', 510)]"]
        dry = self.first[:2] + ["peer_exit mini 15 dry 1 TimeoutError False"]
        result = self.verify(dry + incomplete)
        self.assertNotIn("verified", result[15])
        self.assertNotIn("grade", result[15])
        with self.assertRaises(ValueError):
            self.verify(dry + self.first[2:])
        for code, timed, reason in ((3, False, "limit"), (-9, True, "time")):
            lines = self.first[:5] + [f"peer_exit mini 15 real {code} other {timed}"]
            self.assertNotIn("grade", self.verify(lines + incomplete)[15])
            with self.assertRaises(ValueError):
                self.verify(lines + self.first[5:])
            rows = lines + [
                change(self.first[5], stop=reason),
                *self.first[6:-1],
                change(self.first[-1], stop=reason),
            ]
            self.assertEqual(self.verify(rows)[15]["grade"]["stop"], reason)
        with self.assertRaises(ValueError):
            self.verify(
                self.first[:5]
                + ["peer_exit mini 15 real 1 other False"]
                + self.first[5:]
            )

    def test_checkpoint_counts_and_identity(self):
        mark = p.parse(self.first[4].split(" ", 3)[3])
        previous = p.parse(self.first[3].split(" ", 3)[3])
        for updates in (
            {"attempt": True},
            {"slot": 14},
            {"harness": "oh"},
            {"model": "other"},
            {"network": "online"},
            {"effort": "low"},
            {"calls": 40},
            {"input": 100},
            {"output": -1},
            {"nano": p.CAP + 1},
            {"groups": 11},
            {"cut": 21},
            {"tool_turns": 21},
            {"tools": {"bash": 28}},
            {"tools": {"unknown": 29}},
            {"extra": 1},
        ):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                p.meter(dict(mark, **updates), "mini", 15, previous)
        same = dict(mark, stop="answer", elapsed=31)
        p.meter(same, "mini", 15, mark, finish=True)
        with self.assertRaises(ValueError):
            p.meter(dict(same, nano=mark["nano"] + 1), "mini", 15, mark, finish=True)
        with self.assertRaises(ValueError):
            self.verify(self.first[:4] + [change(self.first[4], output=19403)])

    def test_verdict_integrity_and_postgrade(self):
        for updates in (
            {"f2p_passed": 136},
            {"p2p_total": 3133},
            {"patch": 251},
            {"dirty": 0},
            {"digest": "b" * 64},
            {"apply_failed": True},
            {"reward": True},
            {"slot": 14},
            {"attempt": 2},
            {"input": 100},
            {"stop": "time"},
            {"elapsed": 4.6},
            {"nano": 0},
            {"extra": 1},
        ):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                self.verify(self.first[:-1] + [change(self.first[-1], **updates)])
        for updates in (
            {"nonpassing": 1},
            {"total": 3134},
            {"classes": {"other": 1}},
            {"ids": ["unknown"]},
            {"classes": {"invalid": 0}},
        ):
            with self.assertRaises(ValueError):
                self.verify(
                    self.first[:-2]
                    + [change(self.first[-2], **updates), self.first[-1]]
                )
        with self.assertRaises(ValueError):
            self.verify(trial(self.doc, "mini", 15, empty=True))
        with self.assertRaises(ValueError):
            self.verify(
                self.first + self.second[:-1] + [change(self.second[-1], f2p_passed=0)]
            )
        without_profile = self.first[:-2] + [self.first[-1]]
        self.assertEqual(self.verify(without_profile)[15]["grade"]["reward"], 1)

    def test_distinct_graded_pairs_and_partial_cost(self):
        doc = deepcopy(self.doc)
        doc["mini"]["events"] = self.header + self.first + self.second
        doc["oh"]["events"] = doc["oh"]["events"][:7]
        text = p.report(doc)
        self.assertIn("2 des 4 nouveaux essais", text)
        self.assertIn("62 appels et 0,029279134 USD", text)
        self.assertIn("| mini-swe-agent | 15, 14 | 0/2 | 1/2 | 373 | 42 | +331 |", text)
        self.assertIn("| 15 · OpenHands SDK | Partiel | 20 |", text)
        self.assertIn("| 14 · OpenHands SDK | Sans verdict |", text)
        self.assertNotIn("f" * 14, text)
        self.assertNotIn("a" * 64, text)

    def test_published_report(self):
        first = self.peers["mini"][15]["grade"]
        self.assertEqual(
            p.sha256(p.canonical(first).encode()).hexdigest(),
            "fa25739a072a5e089ad2eba8153275b98e11193086e7d73bc2c88ae7dcde0178",
        )
        self.assertEqual((p.HERE / "provider.md").read_text(), p.report(self.doc))


if __name__ == "__main__":
    unittest.main()
