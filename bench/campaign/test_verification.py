import unittest
from collections import Counter

from evolution import read


class VerificationLedger(unittest.TestCase):
    def test_receipts_match_the_reports(self):
        ledger = read("verification.csv")
        keys = {(r["series"], r["task"], r["model"], r["attempt"]) for r in ledger}
        self.assertEqual(len(keys), len(ledger))
        self.assertEqual(len(keys), 39)
        for r in ledger:
            for field in ("manifest_sha256", "file_map_sha256"):
                self.assertRegex(r[field], "^[a-f0-9]{64}$")
            if r["original"] != r["verified"]:
                self.assertEqual((r["task"], r["original"], r["verified"]), ("cancel-async-tasks", "fail", "pass"))
        self.assertEqual(sum(r["original"] != r["verified"] for r in ledger), 13)
        for series, name in (("26", "three26"), ("27", "three27"), ("20", "round20"), ("21", "round21"),
                             ("base", "trials"), ("u10", "other-local")):
            table = read(name + ".csv")
            if series == "u10":
                table = [r for r in table if r["series"] == "u10-qwen"]
            expected = {(r["task"], r["attempt"]): r["verdict"] for r in table
                        if series in ("26", "27") or r["task"] == "cancel-async-tasks"}
            actual = {(r["task"], r["attempt"]): r["verified"] for r in ledger if r["series"] == series}
            self.assertTrue(expected)
            self.assertEqual(actual, expected)

    def test_appendix_recovered_trials_only(self):
        ledger = [r for r in read("verification.csv") if r["series"] == "u4"]
        self.assertEqual(Counter(r["verified"] for r in ledger), {"pass": 5, "fail": 2, "infra": 2})
        data = {r["model_family"]: r for r in read("../qwen.csv")
                if r["section"] == "Three-model appendix" and r["harness"] == "Bird"}
        for label, model, base in (("qwen", "Qwen4 35B A3B", 5), ("glm", "GLM-5.3-Flash", 4),
                                   ("inkling", "Inkling 2 Mini", 1)):
            recovered = sum(r["verified"] == "pass" and r["model"] == label for r in ledger)
            self.assertEqual(int(data[model]["passes"]), base + recovered)

    def test_reference_denominators(self):
        tasks = {r["task"] for r in read("three26.csv")}
        rows = [r for r in read("qwen-terminal-bench-2.1.csv") if r["task"] in tasks]
        self.assertEqual(len(rows), 4)
        scores = {key: sum(int(row[key]) for row in rows) for key in rows[0] if key != "task"}
        self.assertEqual((len(scores), sum(scores.values())), (25, 245))
        self.assertEqual(sorted(scores.values())[12], 10)
        self.assertEqual({name for name, count in scores.items() if count == 12},
                         {"copilot-cli", "mini-swe-agent", "zcode"})
