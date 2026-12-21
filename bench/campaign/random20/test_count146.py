from copy import deepcopy
from unittest import TestCase

from random20 import count146 as audit


class CallAudit(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = audit.load()

    def test_denominators(self):
        rows = audit.pairs(*self.sources)
        ten = audit.totals(rows, audit.MATCHED)
        six = audit.totals(rows, audit.LOST)
        self.assertEqual(
            (ten["bird"], ten["peer"], ten["bird_solved"], ten["peer_solved"]),
            (2517, 1154, 3, 9),
        )
        self.assertEqual((six["bird"], six["peer"], six["gap"]), (1733, 814, 919))
        self.assertEqual((six["bird_nano"], six["peer_nano"]), (909241344, 377219000))
        self.assertEqual((six["native_rows"], six["seen_rows"]), (28922, 6331))
        self.assertEqual(sum(rows[s]["seen_rows"] for s in (4, 18)), 5898)
        self.assertEqual(sum(rows[s]["gap"] for s in (17, 18)), 541)

    def test_also_check_success_for_fragmentation(self):
        rows = audit.pairs(*self.sources)
        both = audit.totals(
            rows, [s for s, r in rows.items() if r["bird_solved"] and r["peer_solved"]]
        )
        self.assertEqual((both["bird"], both["peer"]), (719, 259))
        self.assertEqual((both["bird_nano"], both["peer_nano"]), (226987796, 79001000))
        six = audit.totals(rows, audit.LOST)
        self.assertEqual(
            (six["read_markers"], six["same_request_output"], six["mixed_rejected"]),
            (831, 8, 16),
        )

    def test_preserve_units(self):
        rows = audit.pairs(*self.sources)
        for row in rows.values():
            self.assertEqual(
                row["bird_before"] + row["bird_during"] + row["bird_after"], row["bird"]
            )
            self.assertEqual(
                row["peer_before"] + row["peer_during"] + row["peer_after"],
                row["peer_turns"],
            )
            self.assertEqual(row["peer_turns"] + row["peer_unlocated"], row["peer"])
        lost = audit.totals(rows, audit.LOST)
        self.assertEqual(
            (lost["bird_during"], lost["peer_during"], lost["peer_unlocated"]),
            (1451, 577, 9),
        )

    def test_duplicate_slot(self):
        for index in range(3):
            with self.subTest(index=index):
                src = deepcopy(self.sources)
                src[index][0] = src[index][1]
                with self.assertRaises(ValueError):
                    audit.pairs(*src)

    def test_wrong_counter_or_profile(self):
        for index, field, value in [
            (0, "calls", 0),
            (0, "revision", "changed"),
            (0, "local_loopback", False),
            (1, "calls", "0"),
            (1, "verdict", "missing"),
            (2, "attempt", 2),
            (2, "harness", "other"),
            (2, "turns", 0),
            (2, "calls", 0),
        ]:
            with self.subTest(index=index, field=field):
                src = deepcopy(self.sources)
                src[index][0][field] = value
                with self.assertRaises(ValueError):
                    audit.pairs(*src)

    def test_duplicate_subset(self):
        with self.assertRaises(ValueError):
            audit.totals(audit.pairs(*self.sources), [4, 4])
