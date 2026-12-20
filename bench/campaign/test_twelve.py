"""The published panel counts attempts only on the assessed revision."""
import csv
import hashlib
import unittest

from doubling import measure, plan
from next24.schedule import HERE as NEXT, allocation, plan_csv
from twelve.references import resources
from twelve.test_meter_check import Receipts
from twelve.test_summary import PanelTests
from twelve import summary, leaderboard

__all__ = ["PanelTests", "Receipts"]


class Campaign(unittest.TestCase):
    def test_exact_12(self):
        rows = summary.read(summary.HERE / "trials.csv")
        self.assertEqual(measure(rows, 12), dict(target=12, trials=36, scored=36, complete_tasks=12, missing=0))
        self.assertEqual(measure(rows, 195)["missing"], 549)

    def test_next_allocation(self):
        rounds = allocation()
        self.assertEqual(len(rounds), 72)
        self.assertEqual((NEXT / "schedule.csv").read_bytes(), plan_csv().encode())
        for n in range(1, 4):
            group = [r for r in rounds if r[3] == n]
            self.assertEqual(len(group), 24)
            self.assertEqual(set(plan(24)), {r[2] for r in group})
            self.assertTrue(all(x[1] != y[1] for x, y in zip(group, group[1:])))
            self.assertEqual(sum(r[1] == "deep-swe" for r in group), 12)

    def test_reference_totals(self):
        payload = (resources.HERE / "task_metrics.csv").read_text(encoding="utf-8")
        self.assertEqual(hashlib.sha256(payload.encode()).hexdigest(), resources.METRICS_SHA)
        for k, body in resources.report(resources.verified(payload)).items():
            self.assertEqual((resources.HERE / k).read_bytes(), body.encode())
        with (resources.HERE / "profiles.csv").open(newline="", encoding="utf-8") as f:
            full = [r for r in csv.DictReader(f) if r["panel"] == "all_12"]
        self.assertEqual(len(full), 25)
        self.assertEqual(sum(int(r["scored"]) for r in full), 900)
        self.assertEqual(sum(int(r["passes"]) for r in full), 616)
        self.assertEqual(sum(int(r["infra_excluded"]) for r in full), 2)

    def test_published_leaderboard(self):
        rows = summary.read(summary.HERE / "trials.csv")
        detailed = leaderboard.detailed(rows)
        self.assertEqual((summary.HERE / "leaderboard.md").read_text(), detailed)
        pool, local = leaderboard.reference()
        self.assertEqual(leaderboard.leaders(pool, "macro"), ("Claude Code", .6186))
        self.assertEqual(leaderboard.leaders(pool, "overall"), ("mini-swe-agent", 93.08))
        self.assertEqual(leaderboard.leaders(pool, "cost_per_trial", cheapest=True), ("pi", .01945))
        self.assertEqual(leaderboard.leaders(local, "total"), ("Copilot CLI, mini-swe-agent", 29))
        self.assertEqual(sum(r["rank"] == "1" for r in pool.values()), 18)
        parts = summary.compare(summary.read(summary.baseline_path()), rows)
        for file, en in [("bench/README.md", True), ("bench/resultats.md", False)]:
            page = (summary.HERE.parents[2] / file).read_text()
            generated = leaderboard.short(en, "campaign", *parts)
            # The fixed history is now collapsible below the live scorecard.
            self.assertIn("\n".join(generated[:2]).rstrip(), page)
            self.assertIn("\n".join(generated[2:]).rstrip(), page)
            # Only the historical panel must reject the obsolete 10/27. The separate
            # live draw goes through exactly ten graded terminal trials out of 27.
            self.assertIn("<details><summary>", page)
            self.assertNotIn("10/27", page.split("<details><summary>", 1)[1].split("<!-- /bird-progress -->", 1)[0])
