import unittest
from decimal import Decimal as D
from random20.cost_flow import groups, report


class CostFlow(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(slot=str(i), status=s, benchmark=b, calls="3", usd=str(i), seconds="25.5")
            for i, (s,b) in enumerate([("fail","deep-swe"),("pass","deep-swe"),("fail","deep-swe"),
                                       ("infra","deep-swe"),("pass","terminal-bench-2.1")],1)
        ]
        self.checks = {str(i):{"patch_bytes":str(n)} for i,n in enumerate([0,7,9],1)}

    def test_partition(self):
        out = groups(self.rows, self.checks, [dict(slot="1", replaced="1", reserved_usd="0.17")])
        self.assertEqual([z[4] for z in out],[D(1),D(3),D(2)])
        self.assertEqual(out[0][5],D(1)/6)
        self.assertEqual(sum(z[2] for z in out),9)
        self.assertEqual(sum(z[3] for z in out),D("76.5"))

    def test_incomplete(self):
        out = groups(self.rows, self.checks, [dict(slot="1", replaced="0", reserved_usd="0.17")])
        self.assertIsNone(out[0][4])
        self.assertEqual(out[1][4],D(3))
        self.assertTrue(all(z[5] is None for z in out))

    def test_missing_grade_is_never_a_loss(self):
        self.assertEqual(groups(self.rows[3:], {}, []), [])

    def test_inconsistent(self):
        with self.assertRaises(ValueError):
            groups(self.rows*2, self.checks, [])
        self.rows[0]["status"]="pass"
        with self.assertRaises(ValueError):
            groups(self.rows, self.checks, [])

    def test_frozen_series_52(self):
        self.assertIn("| 52 | Diff vide | 28 | 3605 | 165,9 | 1,061503 | 87,0 % |",report())
