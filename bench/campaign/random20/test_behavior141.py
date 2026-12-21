from copy import deepcopy
from unittest import TestCase
from xml.etree import ElementTree

from random20 import behavior141 as audit
from random20 import paired88, progress141


class Checks(TestCase):
    def setUp(self):
        self.arms = paired88.experiments()

    def test_paired_only(self):
        for suite in paired88.SUITES:
            before = list(progress141.common(self.arms, suite))
            self.assertTrue(before)
            self.assertTrue(all(v > 117 for v, *_ in before))
            if suite == "deep-swe":
                self.assertNotIn(126, [v for v, *_ in before])
            rows = deepcopy(self.arms)
            rows[139].clear()
            self.assertEqual(
                list(progress141.common(rows, suite)),
                [r for r in before if r[0] != 139],
            )
        for en in (True, False):
            svg = progress141.render(en)
            ElementTree.fromstring(svg)
            self.assertIn("H139", svg)
            self.assertIn("H117", svg)
            self.assertNotIn("H141", svg)

    def test_protect_population(self):
        row = self.arms[139][15]
        row["f2p_total"] += 1
        with self.assertRaises((ValueError, AssertionError)):
            list(progress141.common(self.arms, "deep-swe"))

    def test_aggregate(self):
        success, fail = audit.history(self.arms)
        self.assertEqual((success["n"], fail["n"]), (14, 35))
        self.assertEqual((success["reported"], fail["reported"]), (13, 30))
        self.assertEqual(
            (fail["no_micro"], fail["answer"], fail["answer_assertion"]), (27, 28, 26)
        )
        self.assertEqual(fail["partial"], 24)
        self.assertEqual(fail["old_failed"], 6)
        for k, expected in (
            ("open_checks", 810),
            ("stale", 737),
            ("only_stale", 25),
            ("mixed_refusals", 115),
            ("calls", 12834),
        ):
            self.assertEqual(success[k] + fail[k], expected)

    def test_public_shapes(self):
        rows = {(r["harness"], r["subset"]): r for r in audit.peers()}
        self.assertEqual(len(rows), 16)
        for name in audit.PEERS:
            self.assertEqual(rows[name, "first"]["n"], 11)
            self.assertEqual(rows[name, "all"]["n"], 33)
        deep = rows["deepseek-harness", "all"]
        self.assertEqual(
            (deep["batches"], deep["mixed"], deep["shells"]), (618, 139, 234)
        )
        self.assertEqual(rows["openhands-sdk", "first"]["passed"], 10)

    def test_compare_success_and_failure_within_the_same_public_cell(self):
        comparisons = list(audit.within())
        for row in comparisons:
            self.assertEqual(row["groups"], 15)
        self.assertEqual(comparisons[-1]["pass"], 73.33)
        self.assertEqual(comparisons[-1]["fail"], 80.0)

    def test_triage_shapes_use_counts_only(self):
        from collections import Counter

        from random20.triage141 import states

        rows = list(states(self.arms))
        self.assertEqual(len({item for item, *_ in rows}), 49)
        self.assertEqual(
            Counter(t for _, t, _ in rows),
            {None: 6, "earlier": 25, "uncertain": 13, "failed": 5},
        )
        for _, _, project in rows:
            if project:
                self.assertEqual(set(project), {"head", "made", "check_evidence"})
                self.assertNotIn("command", str(project))
        self.arms[117][9]["counters"]["stale_checks"] = 1000000
        with self.assertRaises(ValueError):
            list(states(self.arms))
