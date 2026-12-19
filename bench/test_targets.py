import unittest

from targets import gaps, leaders


class TargetTests(unittest.TestCase):
    def test_strictly_same_tasks(self):
        names = [r["harness"] for r in leaders()]
        self.assertEqual(names, ["claude-code", "openhands-sdk", "deepseek-harness"])
        reference = {name: (dict.fromkeys("abcd", 3), 3) for name in names}
        with self.assertRaises(ValueError):
            gaps((dict.fromkeys("abce", 1), 1), reference)
        with self.assertRaises(ValueError):
            gaps((dict.fromkeys("abcd", 2), 1), reference)

    def test_no_ranking_from_a_tiny_sample(self):
        reference = {r["harness"]: (dict.fromkeys("abcd", 2), 3) for r in leaders()}
        result = gaps((dict.fromkeys("abcd", 1), 1), reference)
        self.assertIsNone(result["official_rank"])
        self.assertEqual(len(result["rows"]), 3)
        self.assertTrue(all(x["matched_delta_pp"] == 33.3333 for x in result["rows"]))
