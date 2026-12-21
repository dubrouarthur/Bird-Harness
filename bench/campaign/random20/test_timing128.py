"""Regression check for the paired timing study on the frozen public panel."""
import unittest

from random20.timing128 import describe


class Timing(unittest.TestCase):
    def test_cells(self):
        rows = describe()
        self.assertEqual(rows["early", None], (391, 80, 33.12, 28.12, 1.49, 19, 13))
        self.assertEqual(rows["early", 1.25], (391, 58, 34.48, 29.31, 3.64, 13, 10))
        self.assertEqual(rows["late", None], (391, 80, 84.38, 76.88, 7.98, 19, 10))
        self.assertEqual(rows["late", 1.25], (391, 58, 88.79, 82.76, 6.68, 7, 3))
