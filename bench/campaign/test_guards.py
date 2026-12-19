import tempfile
import unittest
from pathlib import Path

from guards import compare


class GuardScore(unittest.TestCase):
    def test_published_results(self):
        scores = compare.paired(compare.HERE / "controls27.csv", compare.HERE / "controls28.csv")
        self.assertEqual(scores, {"edit": (12, 30), "suite": (9, 18)})
        self.assertEqual(compare.draw(scores), (compare.HERE / "comparison.svg").read_text())

    def test_rejects_unpaired_panels(self):
        old = compare.HERE / "controls27.csv"
        data = old.read_text().splitlines()
        with tempfile.TemporaryDirectory() as d:
            alt = Path(d) / "alt.csv"
            for bad in (data[:-1], data + data[1:2],
                        [data[0], data[1].replace("success", "renamed"), *data[2:]],
                        [data[0], data[1].replace("settled", "open", 1), *data[2:]]):
                alt.write_text("\n".join(bad))
                with self.assertRaises(ValueError):
                    compare.paired(old, alt)

    def test_paired_runner_verdicts(self):
        from guards import chart29
        root = chart29.HERE
        a, b = root / "runners28.csv", root / "runners29.csv"
        scores = chart29.paired(a, b)
        self.assertEqual(scores, [(8, 6, 8), (10, 2, 10)])
        self.assertEqual(chart29.chart(scores), (root / "runners.svg").read_text())
        data = b.read_text().splitlines()
        with tempfile.TemporaryDirectory() as d:
            alt = Path(d) / "alt.csv"
            for bad in (data[:-1], data + data[1:2],
                        [data[0], data[1].replace(",0,", ",1,"), *data[2:]]):
                alt.write_text("\n".join(bad))
                with self.assertRaises(ValueError):
                    chart29.paired(a, alt)
