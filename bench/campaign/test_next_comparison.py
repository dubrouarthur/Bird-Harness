import unittest
from decimal import Decimal
from next24 import compare


class PublicPanel(unittest.TestCase):
    def test_exact_profiles(self):
        tb, swe, all_rows = compare.public_slices()
        self.assertEqual(len(all_rows), 25)
        self.assertEqual(sum(r["scored"] for r in all_rows.values()), 1800)
        self.assertEqual(sum(r["infra_excluded"] for r in all_rows.values()), 4)
        for h, row in all_rows.items():
            self.assertEqual(row["passes"], tb[h]["passes"] + swe[h]["passes"])
            self.assertEqual(row["scored"], 72)
        self.assertEqual(compare.kinds(tb, 24), (13, 3, 9))
        self.assertEqual(max(v["passes"] for v in all_rows.values()), 56)
        self.assertEqual(all_rows["openhands-sdk"]["passes"], 56)
        self.assertEqual(max(all_rows, key=lambda h: all_rows[h]["relative"]), "openhands-sdk")
        self.assertEqual(compare.front(all_rows), {"cline", "copilot-cli", "crush", "fx", "goose",
                                                   "mini-swe-agent", "minimax-code", "openhands-sdk"})
        self.assertEqual(compare.comparison(compare.local33()), (compare.HERE/"comparison.md").read_text())

    def test_repricing_is_conditional(self):
        self.assertEqual(compare.counterfactual(100, 9, 6700)[0], 0)
        self.assertEqual(compare.counterfactual(100, 9, 3000)[0], 100)
        for amount in (3001, 2999, 6701, 0, False, 6700.0):
            with self.assertRaises(ValueError):
                compare.counterfactual(100, 9, amount)
        rows = compare.local33()
        self.assertEqual(compare.sensitivity(rows)[0], 9985664)
        self.assertEqual(round(compare.sensitivity(rows)[1], 6), Decimal("0.224169"))
        for r in (dict(rows[0], reserve_usd="0.001"), dict(rows[0], usd_with_reserves="0.0000000001")):
            with self.assertRaises(ValueError):
                compare.sensitivity([r])
