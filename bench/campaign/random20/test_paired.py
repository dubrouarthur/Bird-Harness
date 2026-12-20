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

    def test_matched_cost_counts_failures_and_skips_incidents(self):
        old = [dict(row(1,"pass"),usd=".3"), dict(row(2,"fail"),usd=".1"), dict(row(3,"infra"),usd="10")]
        new = [dict(row(1,"fail"),usd=".2"), dict(row(2,"pass"),usd=".15"), dict(row(3,"pass"),usd=".1")]
        text = "\n".join(paired.brief(True,1,2,old,new,set()))
        self.assertIn("DeepSWE | 1/2 → 1/2 | 1 | 1 | 0.4000 → 0.3500", text)
        self.assertNotIn("Terminal-Bench", text)
        new[1]["status"] = "fail"
        text = "\n".join(paired.brief(False,1,2,old,new,set()))
        self.assertIn("0,4000 → —", text)
        text = "\n".join(paired.brief(False,1,2,old,new,{"2"}))
        self.assertNotIn("0,4000", text)
        self.assertEqual(paired.brief(False,1,2,[],new,set()),[])
