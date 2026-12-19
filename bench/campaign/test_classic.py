import unittest
from classic import compare, read


class Classic(unittest.TestCase):
    def setUp(self):
        self.a, self.b = read("paired26.csv"), read("paired27.csv")

    def test_paired_results(self):
        r = compare(self.a, self.b[::-1])
        self.assertEqual(r["gains"], ["sparql-university", "sqlite-db-truncate"])
        self.assertEqual(r["losses"], ["cancel-async-tasks"])
        self.assertEqual(r["p"], 1.0)

    def test_cannot_drop_or_duplicate_a_task(self):
        for b in (self.b[:-1], self.b + self.b[:1], self.b[:-1]+self.b[:1], self.a):
            with self.assertRaises(ValueError):
                compare(self.a, b)

    def test_exclude_unverified_measurements(self):
        for key,value in (("protocol","early"), ("verdict","diagnostic"), ("verdict","infra"),
                          ("stop","local_deadline"), ("seconds","901"), ("seconds","nan"), ("calls","-1")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(self.a, [dict(self.b[0], **{key:value})]+self.b[1:])
