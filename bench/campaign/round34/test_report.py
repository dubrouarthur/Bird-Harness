"""Small synthetic exports, actual frozen references. No network or inference."""
import unittest
from decimal import Decimal as D

from round34 import report as f


def row(slot, **updates):
    _, bench, task, attempt = f.compare.allocation()[slot - 1]
    result = dict(slot=str(slot), task=task, attempt=str(attempt),
                  panel=f.TB if bench == f.compare.prices.TB else f.REPO,
                  verdict="pass", archived_verdict="pass", stop="answer", calls="1", seconds="7",
                  usd_with_reserves="0.000000340", reserve_usd="0", prompt_tokens="1", output_tokens="1",
                  public_passed="10", public_total="10", contract_passed="2", contract_total="2",
                  delivered="True")
    return dict(result, **updates)


class TestReport(unittest.TestCase):
    def test_strict_intersection(self):
        rows = [row(i) for i in (1, 26, 49, 7, 32, 55)]
        text = f.report(rows)
        self.assertIn("1/12 tâches comparables", text)
        self.assertIn("33 obtient 2/3, Bird 34 obtient 3/3 (+33,3 points)", text)
        self.assertIn("sqlite-db-truncate` | ✓ B × | ✓ ✓ ✓ | —", text)
        self.assertIn("3 | =1/26", text)
        self.assertIn("Indice simulé 70/30", text)
        self.assertEqual(text, f.report(rows[::-1]))

    def test_exclude_incomplete_trios(self):
        pair = [row(1), row(26)]
        for remainder in ([], [row(49, verdict="infra")], [row(49, verdict="not_run", calls="0")],
                          [row(49, verdict="interrupted", stop="budget")]):
            text = f.report(pair + remainder)
            self.assertIn("Aucune tâche avec trois", text)
            self.assertNotIn("Position", text)

    def test_results_at_deadline_and_stalls(self):
        rows = [row(1, archived_verdict="fail", stop="local_deadline"), row(26),
                row(49, verdict="fail", archived_verdict="fail", stop="no_progress")]
        self.assertIn("34 obtient 2/3", f.report(rows))

    def test_unsettled_costs(self):
        rows = [row(1, reserve_usd="0.17", usd_with_reserves="0.170000340"), row(26), row(49)]
        self.assertEqual(f.costs(rows), (D("0.000001020"), D(".17"), D(".170001020")))
        self.assertNotIn("Indice simulé 70/30", f.report(rows))
        rows[0].update(verdict="infra")
        self.assertIn("0,170001020 USD avec réserves", f.report(rows))

    def test_repository_checks_separate(self):
        rows = [row(2, verdict="fail", delivered="False", contract_passed="0"), row(25)]
        text = f.report(rows)
        self.assertIn("tomlkit-toml-table-converters` | × ✓ · | 1/2 | 2/2 | 1/2", text)
        self.assertIn("34 · Dépôts | 2 | 1/2", text)
        self.assertIn("Aucune tâche avec trois", text)

    def test_invalid_export(self):
        for bad in ([row(1)] * 2, [row(1, attempt="2")], [row(1, panel=f.REPO)],
                    [row(1, reserve_usd="1")], [row(1, stop="budget")],
                    [row(1, seconds="NaN")], [row(2, delivered="False")], [row(2, contract_passed="1")]):
            with self.assertRaises(ValueError):
                f.report(bad)

    def test_published_page(self):
        path = f.HERE / "trials.csv"
        if not path.exists():
            self.skipTest("No public export yet")
        with path.open(encoding="utf-8", newline="") as stream:
            text = f.report(list(f.csv.DictReader(stream)))
        self.assertEqual(text, (f.HERE / "report.md").read_text(encoding="utf-8"))

    def test_published_comparison_chart(self):
        from round34 import charts
        if not (f.HERE / "trials.csv").exists():
            self.skipTest("No public export yet")
        with (f.HERE / "trials.csv").open(newline="", encoding="utf-8") as stream:
            svg = charts.chart34(list(f.csv.DictReader(stream)))
        self.assertEqual(svg, (f.HERE / "paired.svg").read_text(encoding="utf-8"))
        self.assertIn("Hors classement officiel", svg)
        with self.assertRaises(ValueError):
            charts.panel(["missing"], {}, {}, ["A", "B"], "test")
