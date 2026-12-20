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


class LocalPosition(unittest.TestCase):
    def test_orders_are_descriptive_and_unrounded(self):
        from twelve.leaderboard import positioning
        values = positioning(compare.local33())
        self.assertEqual(values["passes"], (24, 29, "Copilot CLI, mini-swe-agent", 14, 3))
        self.assertEqual(values["pass_all3"][-2:], (11, 9))
        self.assertEqual(values["relative"][-2:], (13, 0))
        self.assertEqual(round(values["relative"][0], 2), Decimal("71.09"))
        self.assertEqual(values["calls_per_trial"][3], 26)
        self.assertEqual(values["hlb_usd_per_trial"][3], 8)
        self.assertEqual(values["hlb_usd_per_pass"][3], 7)
        self.assertEqual(values["agent_s_per_trial"][3], 1)

    def test_unmatched_panels_have_no_position(self):
        from twelve.leaderboard import positioning
        rows = compare.local33()
        for bad in (rows[:-1], rows+[rows[-1]], rows[:-1]+[rows[0]],
                    *[rows[:-1]+[dict(rows[-1], **{k:v})] for k,v in (
                        ("protocol","other"), ("candidate","other"), ("model","other"), ("effort","low"),
                        ("verdict","infra"), ("reserve_usd","0.1"))]):
            with self.assertRaises(ValueError):
                positioning(bad)

    def test_bird_is_present_in_each_summary(self):
        for file in ("README.md", "docs/fr.md", "bench/README.md", "bench/resultats.md",
                     "bench/quality/README.md", "bench/campaign/README.md"):
            page = (compare.HERE.parents[2] / file).read_text().split("<!-- /bird-progress -->")[0]
            if file in ("README.md", "docs/fr.md"):
                self.assertIn("**Bird 79**", page)
                self.assertIn("**24/26**", page)
                self.assertIn("10/195", page)
                self.assertIn("10/585", page)
                self.assertIn("comparison86-", page)
                self.assertIn("72/72", page)
                self.assertIn("70/72", page)
                self.assertIn("bench/README.md" if file == "README.md" else "bench/resultats.md", page)
                continue
            self.assertIn("Position¹", page)
            self.assertIn("| Bird |", page)
            self.assertIn("=14/26", page)
        self.assertIn("**Bird** | **Non évalué", (compare.HERE.parent / "twelve/leaderboard.md").read_text())
        self.assertIn("| **Bird 33 · local** | **24** | Non mesuré | Non classé", (compare.HERE / "comparison.md").read_text())
