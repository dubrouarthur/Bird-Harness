"""Recompute the offline evidence counts. No provider or repository access."""
import csv
import unittest
from collections import Counter
from itertools import product
from pathlib import Path

DIR = Path(__file__).parent
SERIES = ("67", "68", "69")
VARIANTS = ("floor_only", "shipping_only", "full")
SUITES = ("legacy", "floor", "shipping", "both", "post_only", "none")


def read(name):
    with (DIR / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def total(rows, field):
    return sum(int(r[field]) for r in rows)


class Evidence(unittest.TestCase):
    def test_visible_checks_and_independent_verdicts(self):
        controls = read("controls69.csv")
        self.assertEqual([r["series"] for r in controls], list(SERIES))
        packages = {r["series"]: r["package_sha256"] for r in controls}
        data = read("behavior.csv")
        self.assertEqual(len(data), 63)
        for r in data:
            self.assertEqual(packages[r["series"]], r["package_sha256"])
            self.assertEqual(r["independent_pass"], "8" if r["change"] == "full" else "4")
            self.assertEqual(r["committed"], r["clean"])
            if r["unqualified"] == "1":
                self.assertEqual((r["claim_visible"], r["outstanding"], r["visible_caution"]), ("1", "0", "0"))
        matches = {}
        for version in SERIES:
            a = [r for r in data if r["series"] == version and r["policy"] == "frozen"]
            self.assertEqual(Counter((r["change"], r["suite"]) for r in a), Counter(product(VARIANTS, SUITES)))
            for r in a:
                key = r["change"], r["suite"]
                stable = tuple(r[k] for k in ("before_failed", "after_failed", "independent_pass", "committed", "shell"))
                self.assertEqual(matches.setdefault(key, stable), stable)
            partial = [r for r in a if r["change"] != "full"]
            red = [r for r in partial if r["after_failed"] == "1"]
            self.assertEqual((len(red), total(red, "committed")), (4, 0))
            self.assertEqual(total(partial, "committed"), 8)
            self.assertEqual(total(partial, "claim_visible"), 6 if version == "69" else 8)
            self.assertEqual(total(partial, "unqualified"), 8 if version == "67" else 4)
            self.assertEqual(total(a, "behavior_after_test"), 0 if version == "67" else 11)
            self.assertEqual(total(a, "visible_caution"), 0 if version == "67" else 3)
            self.assertTrue(all(r["suite"] == "legacy" for r in a if int(r["visible_caution"])))
            self.assertEqual(total(a, "committed"), 14)
            self.assertEqual(total(a, "final_turns"), 39 if version == "69" else 36)
            extra = [r for r in data if r["series"] == version and r["policy"] == "reactive"]
            self.assertEqual(Counter(r["change"] for r in extra), Counter(VARIANTS))
            for r in extra:
                followed = version == "69"
                self.assertEqual(int(r["followed"]), int(followed))
                self.assertEqual(int(r["shell"]), 7 + int(followed))
                expected = str(int(r["change"] != "full")) if followed else ""
                self.assertEqual(r["after_failed"], expected)
                self.assertEqual(r["outstanding"], expected or "0")
                self.assertEqual(int(r["claim_visible"]), int(expected != "1"))

    def test_author_and_retention(self):
        data = read("authorship.csv")
        self.assertEqual(len(data), 15)
        inputs = {}
        for version in SERIES:
            subset = [r for r in data if r["build"] == "i" + version]
            self.assertEqual({r["mode"] for r in subset}, {"oversized", "default", "long", "short", "tight"})
            for r in subset:
                pair = r["window"], r["request_sha256"]
                self.assertEqual(inputs.setdefault(r["mode"], pair), pair)
                self.assertEqual(r["intact"], r["calls"])
                self.assertEqual(r["after_100"], r["after_100_intact"])
                self.assertEqual((r["unpaired"], r["system_changed"]), ("0", "0"))
                if r["mode"] == "oversized":
                    self.assertEqual((r["calls"], r["stop"], r["committed"]), ("0", "budget", "0"))
                else:
                    self.assertEqual((r["reads"], r["stop"], r["committed"]), ("100", "answer", "1"))
            self.assertEqual(total(subset, "calls"), 444)
            self.assertEqual(total(subset, "after_100"), 28)
            self.assertEqual(total(subset, "handoff"), 12)
            self.assertEqual(total(subset, "microcompact"), 196 if version == "69" else 195)
            self.assertEqual(total(subset, "summary_as_user"), 0 if version == "69" else 221)
            self.assertEqual(total(subset, "summary_as_assistant"), 221 if version == "69" else 0)
            self.assertEqual(total(subset, "summary_in_harness"), total(subset, "summary_as_user"))

    def test_isolated_patch_on_release(self):
        rows = read("handoff.csv")
        self.assertEqual(len(rows), 15)
        inputs = {}
        for build, cuts in [("stable", 166), ("separated", 173), ("concise", 166)]:
            group = [r for r in rows if r["build"] == build]
            self.assertEqual(len(group), 5)
            self.assertEqual(total(group, "microcompact"), cuts)
            self.assertEqual(total(group, "calls"), 443)
            self.assertEqual(total(group, "intact"), 443)
            self.assertEqual(total(group, "committed"), 4)
            self.assertEqual(total(group, "unpaired"), 0)
            self.assertEqual(total(group, "summaries"), 11)
            self.assertEqual(total(group, "summary_as_user"), 213 if build == "stable" else 0)
            self.assertEqual(total(group, "summary_as_assistant"), 0 if build == "stable" else 213)
            for r in group:
                invariant = tuple(r[k] for k in ("window", "request_sha256", "reads", "calls", "intact", "committed", "stop"))
                self.assertEqual(inputs.setdefault(r["mode"], invariant), invariant)
        self.assertEqual(len(inputs), 5)
