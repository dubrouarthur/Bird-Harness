"""Offline reproduction of the complete public control profiles."""
import copy
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from random20 import chart118, report118  # noqa: E402


class PublicProfiles(unittest.TestCase):
    def test_matched_totals(self):
        rows = report118.read_counts()
        self.assertEqual(len(rows), 165)
        self.assertEqual(sum(r["verdict"]=="pass" for r in rows), 96)
        self.assertEqual(sum(r["piped"] for r in rows), 2402)
        self.assertEqual(report118.report(rows) + "\n", (HERE/"trace118.md").read_text())

    def test_mismatch_and_duplicates(self):
        rows = report118.read_counts()
        for bad in (rows[:-1], [rows[1], *rows[1:]], [dict(rows[0],file_sha256="bad"),*rows[1:]]):
            with self.assertRaises((ValueError, KeyError, AssertionError, RuntimeError)):
                report118.check(copy.deepcopy(bad))

    def test_chart(self):
        ElementTree.fromstring(chart118.comparison())
        self.assertEqual(chart118.comparison(), (HERE/"matched118.svg").read_text())
