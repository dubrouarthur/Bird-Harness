import unittest
from contrast import Receipt, review


def obs(i, a="pass", b="pass", context="a"):
    return Receipt(str(i)*64, context*64, (("X", a), ("Y", b)))


class Verify(unittest.TestCase):
    def setUp(self):
        self.base, self.working = obs(0, "fail", "fail"), obs(1)
        self.variants = {"one": obs(2, "fail"), "two": obs(3, "pass", "fail")}

    def choose(self, other=None, variants=None):
        return review(self.base, self.working, self.working if other is None else other,
                      self.variants if variants is None else variants)

    def test_exact(self):
        self.assertEqual(self.choose().witnesses, ("X", "Y"))
        self.assertEqual(self.choose().action, "distinguished")
        self.assertEqual(self.choose(variants={"one": obs(2, "fail", "fail")}).witnesses, ("X",))

    def test_delivery(self):
        self.assertEqual(self.choose(self.base).action, "inspect_delivery")
        self.assertEqual(self.choose(obs(7)).action, "inspect_difference")

    def test_unstable(self):
        self.assertEqual(self.choose(obs(1, "fail")).action, "unstable")

    def test_regression(self):
        self.working = obs(4, "fail")
        self.assertEqual(self.choose(obs(5)).action, "inspect_working_regression")
        self.assertEqual(self.choose().action, "repair")

    def test_surviving_variant(self):
        self.variants["one"] = obs(7)
        self.assertEqual(self.choose().action, "request_probe")
        self.assertEqual(self.choose().uncovered, ("one",))

    def test_unchanged_base(self):
        self.base = obs(0)
        self.assertEqual(self.choose().uncovered, ("base",))

    def test_invalid_is_not_positive_evidence(self):
        for item in (None, obs(2, "unknown"), obs(2, context="e"), self.working, obs(2, "error"),
                     Receipt("7"*64, "a"*64, (("X", "fail"), ("X", "pass"))),
                     Receipt("7"*64, "a"*64, (("X", "fail"),)), obs(2, "skip")):
            with self.subTest(item=item):
                self.assertEqual(self.choose(variants={"one": item}).action, "unverified")

    def test_bounded(self):
        self.assertEqual(self.choose(variants={}).action, "unverified")
        self.assertEqual(self.choose(variants={"base": self.base}).action, "unverified")
        self.assertEqual(self.choose(variants={str(i):obs(i) for i in range(10)}).action, "unverified")
