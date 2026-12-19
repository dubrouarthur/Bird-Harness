"""Structural tests for the two README images. No renderer or network required."""
import re
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from trends import score_svg as chart

NS = "{http://www.w3.org/2000/svg}"


def labels(root):
    return [t.text for t in root.iter(NS+"text")]


def spans(root, color):
    paths = [p for p in root.iter(NS+"path") if p.get("stroke") == color]
    return [tuple(map(int, re.fullmatch(r"M(\d+) \d+L(\d+) \d+", p.get("d")).groups())) for p in paths]


class ScoreGraphicTests(unittest.TestCase):
    def test_self_contained_accessible_localized(self):
        for en, lang in [(True, "en"), (False, "fr")]:
            svg = chart.render(en=en)
            self.assertEqual(svg, chart.render(en))
            root = ET.fromstring(svg)
            self.assertEqual(root.get("lang"), lang)
            self.assertEqual(root.get("role"), "img")
            self.assertEqual(root.get("aria-labelledby"), "title details")
            self.assertEqual(root.find(NS+"title").get("id"), "title")
            desc = root.find(NS+"desc")
            self.assertEqual(desc.get("id"), "details")
            self.assertIn("No official rank" if en else "Aucun rang officiel", desc.text)
            for name in ("Copilot CLI", "OpenCode", "Qwen Code", "ZCode", "mini-swe-agent"):
                self.assertIn(name, desc.text)
            self.assertNotRegex(svg, r"href=|url\(|<script|<foreignObject|<image")
            self.assertEqual(root.get("viewBox"), f'0 0 {root.get("width")} {root.get("height")}')
            self.assertLess(int(root.get("height")), int(root.get("width")))
            text = labels(root)
            self.assertIn("OpenHands SDK · 91.55" if en else "OpenHands SDK · 91,55", text)
            self.assertIn("5 harnesses · 9/9" if en else "5 harnais · 9/9", text)
            self.assertIn("Ref. 35" if en else "Réf. 35", text)
            for point in chart.fixed_score.rows():
                self.assertIn(f'{point["wins"]}/9', text)
                if point["score"] is not None:
                    score = f'{point["score"]:.2f}'
                    self.assertIn(score if en else score.replace(".", ","), text)
                    self.assertIn(point["rank"], text)
            self.assertEqual(text.count("—"), 4)
            self.assertEqual(text.count("=12/26"), 4)

    def test_line_breaks_and_missing_scores(self):
        root = ET.fromstring(chart.render())
        labels_x = {t.text: int(t.get("x")) for t in root.iter(NS+"text")}
        score = [("32", "33"), ("33", "34"), ("Ref. 35", "35")]
        for color, pairs in [(chart.BLUE, score), (chart.GREEN, [("26", "27")] + score)]:
            self.assertEqual(spans(root, color), [(labels_x[a], labels_x[b]) for a, b in pairs])
        self.assertEqual(len(list(root.iter(NS+"circle"))), 5)
        self.assertEqual(sum(r.get("fill") == chart.GREEN for r in root.iter(NS+"rect")), 7)

    def test_new_pairs_remain_grouped_without_shrinking_the_type(self):
        data = chart.fixed_score.rows()
        data += [dict(data[-1], label=label) for label in ("36-ref", "36", "37")]
        pages = list(chart._pages(data))
        self.assertEqual([len(page) for page in pages], [7, 3])
        self.assertEqual([p["label"] for p in pages[-1]], ["36-ref", "36", "37"])
        before = ET.fromstring(chart.render())
        with patch.object(chart.fixed_score, "rows", return_value=data):
            after = ET.fromstring(chart.render())
        self.assertEqual(after.get("width"), before.get("width"))
        self.assertEqual(int(after.get("height"))-int(before.get("height")), chart.PAGE)
        self.assertIn("Ref. 36", labels(after))
        self.assertEqual(len(spans(after, chart.BLUE)), 5)

    def test_invalid_history_fails_closed(self):
        data = chart.fixed_score.rows()
        for bad in ([], data + [data[-1]], [dict(data[-1], score=None)], [dict(data[-1], wins=10)]):
            with patch.object(chart.fixed_score, "rows", return_value=bad), self.assertRaises(ValueError):
                chart.render()


if __name__ == "__main__":
    unittest.main()
