import tempfile
import unittest
from pathlib import Path

from scope import chart


class ScopePanel(unittest.TestCase):
    def test_paired_totals_and_display(self):
        old, new = (chart.read(chart.HERE / f"checks{version}.csv") for version in (30, 31))
        self.assertEqual(chart.totals(old), (21, 30, 21, 258, 117, 24, 237, 66))
        self.assertEqual(chart.totals(new), (66, 0, 21, 258, 96, 12, 240, 90))
        self.assertFalse(any(old[k][0] and not new[k][0] for k in old))
        self.assertEqual(chart.chart(old, new), (chart.HERE / "scope.svg").read_text())

    def test_rejects_bad_rows(self):
        rows = (chart.HERE / "checks31.csv").read_text().splitlines()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "data.csv"
            for bad in (rows[:-1], [*rows, rows[1]], [rows[0], rows[1].replace("unittest", "typo"), *rows[2:]],
                        [rows[0], rows[1].replace(",0,1,1,", ",0,0,1,"), *rows[2:]]):
                path.write_text("\n".join(bad))
                with self.assertRaises(ValueError):
                    chart.read(path)
