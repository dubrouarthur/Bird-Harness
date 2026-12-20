"""Offline branch coverage is not a solver success rate."""
import csv
from pathlib import Path
import unittest


class StalledReview(unittest.TestCase):
    def test_matched(self):
        with Path(__file__).with_name("idle-review.csv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 24)
        good = {"verified", "missing", "stale", "repair", "focused"}
        rest = {"wrong", "scope", "dirty", "no_request", "no_branch", "already"}
        for version, expected in [("70", [64, 32, 9, 1, 0]), ("71", [69, 65, 28, 5, 5])]:
            by_name = {r["case"]: r for r in rows if r["version"] == version}
            self.assertEqual(set(by_name), good | rest | {"resistant"})
            self.assertEqual([sum(int(by_name[c][k]) for c in good) for k in
                              ("sends", "receipt", "shell", "observed", "valid")], expected)
            for name, row in by_name.items():
                active = version == "71" and name not in rest
                self.assertEqual(int(row["prompt"]), int(active))
                self.assertEqual(row["hint"], ("verified" if name == "resistant" else name) if active else "")
                self.assertEqual(int(row["valid"]), int(name == "already" or (active and name in good)))
            self.assertEqual(by_name["resistant"]["sends"], "13")
            self.assertEqual(by_name["resistant"]["stop"], "no_progress")

    def test_fixed_git_controls(self):
        base = Path(__file__).parent
        with (base / "controls71.csv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r["series"] for r in rows], ["69", "70", "71"])
        self.assertEqual(len({r["package_sha256"] for r in rows}), 3)
        with (base / "controls69.csv").open(encoding="utf-8") as f:
            previous = list(csv.DictReader(f))[-1]
        for key in ("series", "package_sha256", "cli", "app"):
            self.assertEqual(previous[key], rows[0][key])
        for row, cli, app in zip(rows, [1912, 1950, 1976], [2557, 2595, 2621]):
            self.assertRegex(row["package_sha256"], "^[0-9a-f]{64}$")
            self.assertEqual((int(row["cli"]), int(row["app"])), (cli, app))
            self.assertEqual([int(row[k]) for k in ("branches", "expected_deliveries", "double_commits",
                             "valid_changes", "blocked", "checks", "unresolved_valid", "shared",
                             "cli_skip", "app_skip")], [32, 12, 8, 8, 4, 8, 4, 34, 3, 27])
