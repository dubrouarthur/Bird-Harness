import unittest

from . import meter_check as m
from . import summary as s


class Receipts(unittest.TestCase):
    def test_exact_or_fail_closed(self):
        for cached in (0, 17, 100):
            price = 40 * (100 - cached) + 3 * cached + 300 * 30
            self.assertEqual(m.split(100, 30, f"{price}e-9"), cached)
        for price in ("0.1", "0", "nan", "0.000009301", "0.0000093001"):
            with self.assertRaises(ValueError):
                m.split(100, 30, price)

    def test_both_versions_on_identical_deadlines(self):
        rows = list(m.controls(s.HERE))
        self.assertEqual([(r["correct"], r["shell_calls"], r["scripted_turns"]) for r in rows],
                         [(16, 64, 128), (32, 56, 144)])

    def test_derived_prices(self):
        for name, body in m.reconcile(s.read(s.baseline_path()), s.read(s.HERE / "trials.csv")).items():
            self.assertEqual((s.HERE / name).read_bytes(), body.encode())
