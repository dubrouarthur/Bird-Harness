"""Contract checks for the self-verification assay. No network or external code."""
import asyncio
import csv
from pathlib import Path
import unittest

from audit import CASES, CONTROLS, STRATEGIES, audit, interrupt, measurements

BOOKING, SHIPPING, CATALOGUE = CASES


class Interruption(unittest.IsolatedAsyncioTestCase):
    async def test_real_cancellation_preserves_a_confirmed_effect(self):
        for case in CASES:
            for schedule in CONTROLS:
                for point in ("before", "after"):
                    with self.subTest(case=case.name, schedule=schedule, point=point):
                        row = await interrupt(case, schedule, point)
                        self.assertEqual(row.cancellation, "cancelled")
                        self.assertEqual(row.stopped, case.cancelled_before if point == "before" else case.committed)
                        self.assertEqual(row.reply, case.reply)
                        self.assertEqual(row.resumed, case.committed)

    async def test_identical_replies_but_double_dispatch(self):
        valid = await interrupt(SHIPPING, "normal", "after")
        mutant = await interrupt(SHIPPING, "late_key", "after")
        self.assertEqual(mutant.cancellation, valid.cancellation)
        self.assertEqual(mutant.reply, valid.reply)
        self.assertEqual(mutant.stopped, valid.stopped)
        self.assertEqual(mutant.resumed, ("east", "east"))
        self.assertEqual(valid.resumed, ("east",))

    async def test_zero_effect_is_not_a_valid_retry(self):
        row = await interrupt(SHIPPING, "key_before_send", "before")
        self.assertEqual(row.reply, "accepted")
        self.assertEqual(row.resumed, ())

    async def test_provisional_hold_hidden_by_resume(self):
        row = await interrupt(BOOKING, "leaked_hold", "before")
        self.assertEqual(row.stopped, (True, False, 0))
        self.assertEqual(row.resumed, BOOKING.committed)

    async def test_snapshot_at_pause_exposes_non_atomic_update(self):
        row = await interrupt(CATALOGUE, "visible_partial", "before")
        self.assertEqual(row.pending, (("spring",), 0))
        self.assertEqual(row.stopped, CATALOGUE.cancelled_before)
        self.assertEqual(row.resumed, CATALOGUE.committed)

    async def test_cancellation_result_matters_even_with_correct_effects(self):
        row = await interrupt(BOOKING, "swallow_cancel", "before")
        self.assertEqual(row.cancellation, "returned")
        self.assertEqual(row.stopped, BOOKING.cancelled_before)
        self.assertEqual(row.resumed, BOOKING.committed)

    async def test_volatile_key_only_fails_on_cold_restart(self):
        warm = await interrupt(SHIPPING, "volatile_key", "after")
        cold = await interrupt(SHIPPING, "volatile_key", "after", restart=True)
        self.assertEqual(warm.resumed, ("east",))
        self.assertEqual(cold.resumed, ("east", "east"))
        self.assertEqual(warm.reply, cold.reply)
        result, markers = await audit(SHIPPING, "volatile_key")
        self.assertEqual(result, [0, 0, 0, 0, 0, 1])
        self.assertEqual(markers, ["after.cold_resume"])

    async def test_panel_and_csv_are_reproducible_without_task_leaks(self):
        existing = asyncio.all_tasks()
        rows = await measurements()
        self.assertEqual(asyncio.all_tasks(), existing)
        self.assertEqual(len({(r[0], r[1]) for r in rows}), 22)
        for row in rows:
            self.assertEqual(row[3:-1], sorted(row[3:-1]))
        self.assertEqual(sum(r[2] for r in rows), 16)
        self.assertEqual([sum(r[i] for r in rows if r[2]) for i in range(3, 3 + len(STRATEGIES))],
                         [1, 3, 5, 7, 15, 16])
        self.assertTrue(all(not any(r[3:-1]) for r in rows if not r[2]))
        with Path(__file__).with_name("measurements.csv").open(newline="", encoding="utf-8") as file:
            recorded = list(csv.reader(file))
        self.assertEqual(recorded[0][3:-1], list(STRATEGIES))
        self.assertEqual(recorded[1:], [list(map(str, row)) for row in rows])


if __name__ == "__main__":
    unittest.main()
