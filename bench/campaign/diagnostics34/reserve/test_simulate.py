"""Standard library checks for the offline budget simulator."""
import csv
from io import StringIO
from pathlib import Path
import unittest

import simulate as s


class Money(unittest.TestCase):
    def test_exact_decimal(self):
        self.assertEqual(s.nanos("0.000000001"), 1)
        self.assertEqual(s.nanos("1.30"), s.BATCH)
        for value in ("0.0000000009", "NaN", "1e-10", "0.", "-1", 0.1):
            with self.assertRaises(ValueError):
                s.nanos(value)

    def test_invalid_budget(self):
        for args in ((1.0, 3), (False, 1), (-1, 0), (12, 4), (0, -1)):
            with self.assertRaises(ValueError):
                s.simulate(*args)
        for options in (dict(active=-1), dict(wide=True), dict(uncertain=None), dict(minimum=0)):
            with self.assertRaises(ValueError):
                s.simulate(0, 0, **options)

    def test_full_uncached_plus_two_margins(self):
        self.assertEqual(s.FULL_COST, 159_907_840)
        self.assertEqual(s.MARGIN, 92_160)
        self.assertEqual(s.WIDE_MARGIN, 10_092_160)
        self.assertEqual(s.simulate(0, 0), s.Proposal(393216, 159907840, 160000000, 170000000))

    def test_fixed_never_shrinks(self):
        threshold = s.SESSION-s.SESSION_HOLD
        self.assertEqual(s.simulate(threshold, threshold).max_output, 393216)
        self.assertIsNone(s.simulate(threshold+1, threshold+1))
        self.assertEqual(s.simulate(threshold+1, threshold+1, local=True).max_output, 393215)

    def test_global_exact(self):
        for active in range(4):
            threshold = s.BATCH-(1+active)*s.BATCH_HOLD
            for local in (True, False):
                self.assertIsNotNone(s.simulate(0,threshold,active=active,local=local))
                self.assertIsNone(s.simulate(0,threshold+1,active=active,local=local))

    def test_missing_receipt_and_parallel_ceiling(self):
        for local in (True, False):
            self.assertIsNone(s.simulate(0,0,active=4,local=local))
            self.assertIsNone(s.simulate(0,0,uncertain=True,local=local))
            self.assertIsNone(s.simulate(s.SESSION+1,s.SESSION+1,local=local))
            self.assertIsNone(s.simulate(0,s.BATCH+1,local=local))

    def test_positive_floor(self):
        for wide,margin in ((True,s.WIDE_MARGIN),(False,s.MARGIN)):
            for minimum in (1, 1180, 4096, 393216):
                spent=s.SESSION-(s.INPUT_COST+margin+minimum*s.OUTPUT_RATE)
                opts=dict(local=True,minimum=minimum,wide=wide)
                self.assertEqual(s.simulate(spent,spent,**opts).max_output,minimum)
                self.assertIsNone(s.simulate(spent+1,spent+1,**opts))

    def test_maximal_safe_output(self):
        for wide,margin in ((True,s.WIDE_MARGIN),(False,s.MARGIN)):
            for spent in range(0,s.SESSION+1,10319):
                result=s.simulate(spent,spent,local=True,wide=wide)
                remaining=s.SESSION-spent
                if result is None:
                    self.assertLess(remaining, s.INPUT_COST+margin+s.OUTPUT_RATE)
                    continue
                self.assertTrue(1 <= result.max_output <= s.OUTPUT)
                self.assertEqual(result.worst_bill, 1048576*40+300*result.max_output)
                self.assertLess(result.worst_bill,result.session_hold)
                self.assertEqual(result.session_hold,result.worst_bill+margin)
                self.assertLessEqual(result.session_hold,remaining)
                self.assertEqual(result.batch_hold,s.BATCH_HOLD)
                if result.max_output<s.OUTPUT:
                    self.assertGreater(result.session_hold+s.OUTPUT_RATE,remaining)


class Export(unittest.TestCase):
    def test_amounts(self):
        spent,stops=s.totals()
        self.assertEqual(spent,777856352)
        self.assertEqual(len(stops),5)
        self.assertEqual(len({(r.task,r.attempt) for r in stops}),5)
        self.assertEqual(sum(bool(s.simulate(r.spent,spent,local=True,minimum=4096)) for r in stops),4)

    def test_decisions(self):
        rows=list(csv.DictReader(StringIO(s.compare())))
        self.assertEqual([int(r["reference_max_output"]) for r in rows],[0]*5)
        self.assertEqual([int(r["local_max_output"]) for r in rows],[1180,387109,393158,157161,357381])
        self.assertEqual([int(r["local_wide_max_output"]) for r in rows],[0,353776,359824,123827,324047])
        self.assertEqual([int(r["serial_local_max_output"]) for r in rows],[1180,387109,393158,0,0])
        self.assertEqual(int(rows[-1]["serial_pre_batch_left_nusd"]),161880428)

    def test_frozen_csv(self):
        self.assertEqual(Path(__file__).with_name("limits.csv").read_bytes(),s.compare().encode())


if __name__ == "__main__":
    unittest.main()
