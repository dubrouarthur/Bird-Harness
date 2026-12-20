import unittest

from random20.feedback84 import closing87 as c


class Closing87Tests(unittest.TestCase):
    def test_pairs(self):
        for stage, (n, _) in c.LIMITS.items():
            src = c.rows(stage)
            own = c.validate(stage, src)
            self.assertEqual(len(own), n * 2)
            self.assertEqual(own, c.validate(stage, reversed(src)))
            for bad in (src[:-1], src + [src[0]], [dict(src[0], calls=37), *src[1:]],
                        [dict(src[0], result=1 - int(src[0]["result"])), *src[1:]]):
                with self.assertRaises(ValueError):
                    c.validate(stage, bad)

    def test_exposure(self):
        src = c.rows("wide87")
        for r in src:
            if r["build"] == "base" and int(r["case"]) >= 12:
                r["seed"] = "4"
                break
        with self.assertRaises(ValueError):
            c.validate("wide87", src)

    def test_report(self):
        for en in (True, False):
            self.assertIn("bench/campaign/random20/feedback84/closing87.md",
                          "\n".join(c.brief(en, "bench/campaign")))
        self.assertIn("[Script 36 appels](wide87.sh)", c.details())
