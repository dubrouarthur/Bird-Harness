"""Public receipts plus synthetic in-memory waves. Never write fixtures or contact a provider."""
import csv
import io
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from random20 import progression as figure
from random20 import results


NS = "{http://www.w3.org/2000/svg}"


def wave(terminal, swe, *, missing=(), incidents=()):
    counts = dict(zip(figure.BENCHES[:2], (terminal, swe)))
    rows = []
    for r in csv.DictReader(io.StringIO(results.draw.plan())):
        slot, key = int(r["slot"]), r["benchmark"]
        if slot in missing:
            continue
        status = "infra" if slot in incidents else ("pass" if counts[key] > 0 else "fail")
        counts[key] -= int(status == "pass")
        rows.append(dict(r, status=status, revision="a"*40, calls="1", usd="0.001", seconds="1"))
    return results.summarize(rows, "a"*40)


def render(*waves, en=True):
    entries = [(str(i+35), w) for i, w in enumerate(waves)]
    with patch.object(results, "entries", return_value=entries):
        return ET.fromstring(figure.render(en))


def labels(root):
    return [t.text for t in root.iter(NS+"text")]


def curves(root):
    return [p for p in root.iter(NS+"path") if p.get("stroke") in figure.COLORS]


class ProgressionTests(unittest.TestCase):
    def test_bounds_with_no_data_and_whole_wave(self):
        controls = results.reference()
        self.assertEqual(results.bounds(wave(0,0,missing=range(1,61)), controls), (0,1,1,26))
        lo,hi,b,w = results.bounds(wave(27,0),controls)
        self.assertEqual(lo,hi)
        self.assertEqual(lo,results.D("0.5"))
        self.assertEqual(b,w)
        self.assertEqual(b,1+sum(x>lo for x in controls["overall"].values()))

    def test_bounds_for_incident_and_unequal_suite_sizes(self):
        controls = results.reference()
        # Slot 3 is a DeepSWE trial. One unknown changes the macro by 1/66.
        lo,hi,b,w = results.bounds(wave(0,0,incidents=(3,)),controls)
        self.assertEqual(lo,0)
        self.assertEqual(hi,results.D(1)/33/2)
        self.assertLessEqual(b,w)

    def test_registered_receipts(self):
        for en in (True, False):
            svg = figure.render(en)
            root = ET.fromstring(svg)
            self.assertEqual(root.get("lang"), "en" if en else "fr")
            self.assertEqual(root.get("aria-labelledby"), "title details")
            self.assertIn("No official rank" if en else "Aucun rang officiel", root.find(NS+"desc").text)
            self.assertNotRegex(svg, r"href=|url\(|<image|<script")
            text = labels(root)
            for name in ("Cline, goose", "DeepSeek Harness", "goose"):
                self.assertIn(name, text)
            for score in ("66.67 %", "72.73 %", "65.15 %"):
                self.assertIn(score if en else score.replace(".", ","), text)
            for series, summary in results.entries():
                self.assertIn(series, text)
                for r in summary.values():
                    self.assertIn(f'{r["graded"]}/{3*r["target"]}', text)
            self.assertEqual(root.get("viewBox"), f'0 0 {root.get("width")} {root.get("height")}')

    def test_zero_receipts_one_wave_and_partial_coverage_show_no_curve(self):
        for batch in (wave(0, 0, missing=range(1, 61)), wave(26, 32, missing=(1,), incidents=(3,))):
            root = render(batch)
            self.assertFalse(curves(root))
            self.assertEqual(labels(root).count("Pending"), 3)
            self.assertFalse(any("/26" in t for t in labels(root)))
        self.assertIn("58/60", labels(root))
        self.assertNotIn("100.00 %", labels(root))

    def test_infrastructure_incident_prevents_one_rank_and_macro(self):
        root = render(wave(18, 30, incidents=(3,)))
        self.assertIn("32/33", labels(root))
        self.assertIn("59/60", labels(root))
        self.assertIn("66.67 % · =1/26", labels(root))
        self.assertEqual(labels(root).count("Pending"), 2)
        self.assertFalse(curves(root))

    def test_zero_is_valid_and_macro_is_not_the_pooled_rate(self):
        root = render(wave(27, 0))
        self.assertIn("100.00 % · 1/26", labels(root))
        self.assertTrue(any(x.startswith("0.00 % · ") for x in labels(root)))
        self.assertTrue(any(x.startswith("50.00 % · ") for x in labels(root)))
        self.assertFalse(any("45.00 %" in x for x in labels(root)))
        self.assertFalse(curves(root))
        self.assertFalse(list(root.iter(NS+"circle")))

    def test_links_only_neighboring_completed_suites(self):
        full, partial = wave(14, 17), wave(14, 17, missing=(3,))
        chart = render(full, partial, full)
        self.assertEqual([p.get("stroke") for p in curves(chart)], [figure.COLORS[0]]*2)
        self.assertEqual(len(curves(render(full, full))), 3)
        self.assertFalse(curves(render(full, wave(0, 0, missing=range(1, 61)), full)))

    def test_long_history_repeats_headers_without_reducing_font_size(self):
        one = wave(12, 14)
        chart = render(*([one] * 17), en=False)
        self.assertEqual(labels(chart).count("DeepSWE 1.1"), 3)
        for series in range(35, 52):
            self.assertIn(str(series), labels(chart))
        self.assertEqual(chart.get("width"), render(one).get("width"))
        self.assertGreater(int(chart.get("height")), int(render(one).get("height")))
        self.assertGreaterEqual(min(int(n.get("font-size")) for n in chart.iter(NS+"text")), 17)

    def test_detect_summary_or_control_drift(self):
        broken = wave(1, 1)
        broken["overall"]["rate"] = 0
        with self.assertRaises(ValueError):
            render(broken)
        broken = wave(1, 1)
        broken["deep-swe"]["covered"] -= 1
        with self.assertRaises(ValueError):
            render(broken)
        controls = results.reference()
        controls["overall"].popitem()
        with patch.object(results, "reference", return_value=controls), self.assertRaises(ValueError):
            render(wave(1, 1))


if __name__ == "__main__":
    unittest.main()
