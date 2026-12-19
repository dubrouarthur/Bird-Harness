import csv
import unittest
from xml.etree import ElementTree as ET

from evolution import read
from six_tasks.summary import HERE, check, plot, results


class SixTasks(unittest.TestCase):
    def setUp(self):
        self.rows = read("six_tasks/trials.csv")

    def test_scored_panel_only(self):
        check(self.rows[::-1])
        for rows in [self.rows[1:], self.rows[:-1]+self.rows[:1]]:
            with self.assertRaises(ValueError):
                check(rows)
        for key, value in (("candidate", "mix"), ("effort", "low"), ("verdict", "infra"),
                           ("calls", "0"), ("usd_with_reserves", "nan"), ("seconds", "901"),
                           ("stop", "local_deadline"), ("snapshot_sha256", "missing")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                check([{**self.rows[0], key: value}, *self.rows[1:]])
        with self.assertRaises(ValueError):
            check([dict(r, usd_with_reserves="0.10") for r in self.rows])

    def test_comparators_and_extension(self):
        first, old, common, extra, total = results()
        self.assertEqual((first["wins"], old["wins"], common["n"], extra["n"], total["n"]), (9, 10, 12, 6, 18))
        self.assertEqual(common["task"]+extra["task"], total["task"])
        for k in ("wins", "calls", "tokens", "cost"):
            self.assertAlmostEqual(common[k]+extra[k], total[k])
        with (HERE/"counts.csv").open() as f:
            controls = list(csv.DictReader(f))
        self.assertEqual(len(controls), 25)
        self.assertEqual(sum(int(r["total"]) for r in controls), 387)
        self.assertEqual(sum(int(r["total"]) == 18 for r in controls), 3)

    def test_current_figure(self):
        svg = plot(*results())
        self.assertEqual(svg, (HERE/"progress.svg").read_text())
        self.assertIsNotNone(ET.fromstring(svg).find("{*}desc"))


class PytestSelection(unittest.TestCase):
    def test_isolated_patch(self):
        old, new = (read(f"six_tasks/selection/pytest{n}.csv") for n in (31, 32))
        self.assertEqual(len(old), 36)
        self.assertEqual(len(new), 36)
        self.assertEqual(sum(int(r["ok"]) for r in old), 8)
        self.assertEqual(sum(int(r["ok"]) for r in new), 36)
        cases = ("flag", "history", "followup", "exit", "header", "expect_open")
        self.assertEqual([[r[k] for k in cases] for r in old], [[r[k] for k in cases] for r in new])
        panel = read("six_tasks/selection/parity.csv")
        self.assertEqual(len(panel), 160)
        self.assertEqual(len({r["case"] for r in panel}), 160)
        self.assertTrue(all(r["cli_unchanged"] == "1" for r in panel))
        for key, n in (("cli_turns", 551), ("cli_commands", 297), ("atelier_commands", 297)):
            self.assertTrue(all(r[key+"_31"] == r[key+"_32p"] for r in panel))
            self.assertEqual(sum(int(r[key+"_32p"]) for r in panel), n)
        changes = [r for r in panel if r["atelier_unchanged"] == "0"]
        self.assertEqual(len(changes), 18)
        self.assertTrue(all((r["atelier_open_31"], r["atelier_open_32p"]) == ("0", "1") for r in changes))
