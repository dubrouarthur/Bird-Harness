import tempfile
import unittest
from pathlib import Path

from delivery import chart


class DeliveryScore(unittest.TestCase):
    def test_published(self):
        old, new = (chart.read(chart.HERE / f"git{v}.csv") for v in (29, 30))
        self.assertEqual(list(map(sum, zip(*old.values()))), [236, 24, 4, 8])
        self.assertEqual(list(map(sum, zip(*new.values()))), [260, 34, 24, 34])
        for label in ("8/34", "34/34"):
            self.assertIn(label, chart.chart(old, new))
        self.assertEqual(chart.chart(old, new), (chart.HERE / "delivery.svg").read_text())

    def test_rejects_bad_panel(self):
        data = (chart.HERE / "git30.csv").read_text().splitlines()
        with tempfile.TemporaryDirectory() as d:
            alt = Path(d) / "alt.csv"
            for bad in (data[:-1], data + data[1:2],
                        [data[0], data[1].replace("cache", "wrong"), *data[2:]],
                        [data[0], data[1].replace(",0,1,0,1", ",0,1,1,1"), *data[2:]]):
                alt.write_text("\n".join(bad))
                with self.assertRaises(ValueError):
                    chart.read(alt)
