import unittest
from random20 import paired

def row(slot, status, bench="deep-swe", attempt="1"):
    return dict(slot=str(slot), benchmark=bench, task=str(slot), attempt=attempt, status=status)

class PairingTests(unittest.TestCase):
    def test_strict_intersection(self):
        left = [row(i, s) for i,s in enumerate(("pass","pass","fail","fail","infra","pass","fail"),1)]
        right = [row(i,s) for i,s in enumerate(("pass","fail","pass","fail","pass","infra"),1)]
        a = paired.match(left, right[::-1], "deep-swe")
        self.assertEqual(paired.movement(a),(1,1,1,1))
        self.assertEqual([r["slot"] for r,_ in a], list("1234"))
        self.assertFalse(paired.match(left,right,"terminal-bench-2.1"))

    def test_alignment_and_duplicates(self):
        r = row(1,"pass")
        for changed in [dict(r, attempt="2"),dict(r, task="different"),dict(r,benchmark="other")]:
            with self.assertRaises(ValueError):
                paired.match([r],[changed],"deep-swe")
        with self.assertRaises(ValueError):
            paired.match([r,r],[r],"deep-swe")

    def test_real_receipts(self):
        pairs = paired.report()
        self.assertIn("Évolution",pairs[0])
        self.assertIn("terminal-bench-2.1","".join(pairs))
        self.assertIn("deep-swe","".join(pairs))
