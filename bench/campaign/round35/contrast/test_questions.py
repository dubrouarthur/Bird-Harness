import unittest

from challenge import boundaries, choose


class Questions(unittest.TestCase):
    def test_no_differing_observation(self):
        self.assertEqual(choose([(42, 42), (None, 42), (0, 0)]), ())
        self.assertEqual(choose([]), ())

    def test_no_popularity_vote(self):
        candidates = [("a", "a", "b"), ("x", "x", "x"), ("w", "y", "w")]
        self.assertEqual(choose(candidates), (0, 2))
        self.assertEqual(choose([tuple(reversed(x)) for x in candidates]), (0, 2))

    def test_distinct_type_and_budget(self):
        rows = [(("int", 1), ("bool", True), ("int", 1)), ("a", "a", "b")]
        self.assertEqual(choose(rows, 1), (0,))
        self.assertEqual(choose(rows), (0, 1))

    def test_more_evidence_per_observation(self):
        self.assertEqual(choose([("a", "a", "b"), ("x", "y", "z")]), (1,))

    def test_reject_ambiguous_matrix(self):
        for matrix in ([("a", "b"), ("c",)], [("a",)], [(1, 2)] * 513):
            with self.assertRaises(ValueError):
                choose(matrix)

    def test_simple_mutations(self):
        inputs = ["AB3", "AB2"]
        result = list(boundaries(inputs))
        self.assertIn("AB9", result)
        self.assertIn("ABX", result)
        self.assertFalse(set(inputs).intersection(result))
        self.assertEqual(len(result), len(set(result)))
