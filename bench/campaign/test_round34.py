"""Public Qwen sample. Prevent simulated ranks from being presented as measurements."""
import json
from decimal import Decimal as D
from unittest import TestCase

from round34 import frontier as f


class ReferenceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.n, cls.cost, cls.public, cls.first, cls.tasks = f.analysis()

    def test_exact_baseline(self):
        self.assertEqual(self.n, 24)
        self.assertEqual(len(self.tasks), 12)
        self.assertEqual(sum(r[1] for r in self.tasks), self.n)
        self.assertEqual(sum(r[4] for r in self.tasks), 1123)
        self.assertEqual(sum(r[6] for r in self.tasks), 2096312)
        self.assertEqual(self.first, ["copilot-cli", "mini-swe-agent"])
        self.assertEqual(f.evaluate(self.n, self.cost, self.public)[2], 13)

    def test_only_simulations_move_the_ceiling(self):
        for wins in range(24, 34):
            with self.subTest(wins=wins):
                x = f.limit(wins, self.public)
                x1, x2 = f.evaluate(wins, x - D("1e-10"), self.public)[:2]
                y1, y2 = f.evaluate(wins, x + D("1e-10"), self.public)[:2]
                self.assertGreater(x1, x2)
                self.assertLess(y1, y2)
        self.assertEqual(f.evaluate(31, self.cost, self.public)[2], 2)
        self.assertEqual(f.evaluate(32, self.cost, self.public)[2], 1)
        self.assertEqual(f.evaluate(30, D("0.005"), self.public)[2], 1)
        self.assertEqual(f.evaluate(30, D("0.0051"), self.public)[2], 2)
        self.assertLess(f.limit(24, self.public), min(x["hlb_usd_per_trial"] for x in self.public.values()))

    def test_published(self):
        self.assertEqual(f.page(), (f.HERE / "frontier.md").read_text(encoding="utf-8"))
        data = json.loads((f.HERE / "delivery/results.json").read_text(encoding="utf-8"))
        self.assertEqual(data["summary"]["snapshots"], 63)
        self.assertEqual(len(data["receipt_diagnostics"]), 8)
        self.assertEqual(data["summary"]["correct_but_not_delivered"], 7)
