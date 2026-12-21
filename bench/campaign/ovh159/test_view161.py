"""Public aggregate and dashboard checks. Files are rendered only in memory."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch
from xml.etree import ElementTree

import dashboard
from ovh159 import ds161, ovh161, view161, view162


class ViewTest(unittest.TestCase):
    def setUp(self):
        self.rows = view161.load()
        self.index = ovh161.validate(self.rows)

    def test_complete_revisions_and_summary_use_different_denominators(self):
        self.assertEqual(
            view161.complete(self.index),
            [
                ("H117", 15, 407),
                ("H159", 16, 272),
                ("H160", 16, 316),
                ("H161", 17, 182),
            ],
        )
        self.assertEqual(view161.paired(self.index, "git"), (16, 15, 16))
        for en in (True, False):
            brief = view161.brief(en)
            self.assertIn("17/18", brief)
            self.assertIn("182", brief)
            for suite in ("python", "git"):
                size, bird, mini = view161.paired(self.index, suite)
                if size:
                    self.assertIn(f"({bird}/{size})", brief)
                    self.assertIn(f"({mini}/{size})", brief)
            self.assertIn("ovh161.md", brief)
            self.assertIn("ds161.md", brief)
            self.assertIn("No official rank" if en else "Aucun rang officiel", brief)

    def test_markdown_and_costs_use_paired_grades(self):
        for en in (True, False):
            brief = view161.brief(en)
            lines = [line for line in brief.splitlines() if line.startswith("| [")]
            self.assertEqual(len(lines), 3)
            self.assertIn("mini-swe-agent v2.4.6", brief)
            self.assertIn("| 16/18 |", lines[0])
            self.assertIn(
                "93.8% (15/16)<br>***$0.031***"
                if en
                else "93,8 % (15/16)<br>***0,031 $***",
                lines[0],
            )
            self.assertIn(
                "**100.0% (16/16)**<br>*$0.036*"
                if en
                else "**100,0 % (16/16)**<br>*0,036 $*",
                lines[0],
            )
            self.assertIn("Python", lines[1])
            self.assertIn("DeepSWE 1.1", lines[2])

    def test_one_sided_deepswe_is_excluded_from_both_averages(self):
        data = {
            (s, a): SimpleNamespace(grade=None)
            for s in ds161.SLOTS
            for a in ("bird", "mini")
        }
        first, second, third = ds161.SLOTS[:3]
        data[first, "bird"].grade = {"reward": 1, "nano_est": 40000000}
        data[first, "mini"].grade = {"reward": 0, "nano_est": 30000000}
        data[second, "bird"].grade = {"reward": 1, "nano_est": 60000000}
        data[second, "mini"].grade = {"reward": 1, "nano_est": 10000000}
        data[third, "mini"].grade = {"reward": 1, "nano_est": 999999999}
        with patch.object(ds161, "collect", return_value=data):
            line = next(x for x in view161.brief(True).splitlines() if "DeepSWE" in x)
            self.assertIn(
                "| 2/11 | **100.0% (2/2)**<br>*$0.050* | 50.0% (1/2)<br>***$0.020*** |",
                line,
            )
            data[first, "bird"].grade = data[second, "bird"].grade = None
            self.assertIn("| 0/11 | — | — |", view161.brief(True))

    def test_tied_display_does_not_create_a_winner(self):
        cells = view161._cells(True, 2, [(1, 10000000), (1, 10000001)])
        self.assertEqual(cells, ["50.0% (1/2)<br>*$0.005*"] * 2)

    def test_partial_git_series_cannot_claim_18_grades(self):
        self.index["git", "all", "bird-on", ""]["graded"] = 17
        with self.assertRaises(ValueError):
            view161.complete(self.index)

    def test_svg_labels_and_proportions(self):
        for en in (True, False):
            figure = ElementTree.fromstring(view161.chart(en, self.rows))
            self.assertEqual(figure.attrib["role"], "img")
            self.assertIn("Git", figure.findtext("{*}title"))
            desc = figure.findtext("{*}desc")
            self.assertIn("mini-on 16/16", desc)
            self.assertIn("15/16", desc)
            for label, score, calls in view161.complete(self.index):
                row = figure.find(f".//{{*}}g[@id='{label}']")
                self.assertEqual(
                    [x.text for x in row.findall("{*}text")],
                    [label, f"{score}/18", str(calls)],
                )
                bars = row.findall("{*}rect")
                self.assertEqual(len(bars), 20)
                self.assertEqual(
                    sum(r.attrib["fill"] == "#0b796c" for r in bars[:18]), score
                )
                ratio = float(bars[-1].attrib["width"]) / float(
                    bars[-2].attrib["width"]
                )
                self.assertAlmostEqual(ratio, calls / 500)

    def test_dashboard_has_both_languages_and_current_reports(self):
        files = dashboard.generate()
        self.assertEqual(files["ovh159/ovh161.md"], ovh161.report(self.rows))
        self.assertEqual(
            files["ovh159/ds161.md"],
            ds161.report(ds161.parse(ds161.SOURCE.read_bytes())) + "\n",
        )
        for en, locale in ((True, "en"), (False, "fr")):
            key = f"ovh159/git161-{locale}.svg"
            self.assertEqual(files[key], view161.chart(en, self.rows))
            for render in (dashboard.dashboard, dashboard.readme):
                lines = render(en, "bench/campaign")
                self.assertEqual(lines[0], view162.brief(en))
                self.assertIn(view161.brief(en), lines[0])
                self.assertIn("bench/campaign/" + key, lines[2])
                self.assertLess(
                    lines.index(lines[0]), lines.index(dashboard.git159.brief(en))
                )


if __name__ == "__main__":
    unittest.main()
