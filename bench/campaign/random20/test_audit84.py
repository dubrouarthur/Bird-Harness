import unittest
from fractions import Fraction
from decimal import Decimal
from random20 import live79, audit84, results


class Pairing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel, cls.data=live79.snapshot("matched79.csv")
        cls.old=results.read(audit84.HERE/"trials52.csv")

    def test_exact_common_panel(self):
        r=audit84.paired(self.data,live79.VERSION)
        self.assertEqual((r["wins"],r["losses"],r["unpaired"]),(1,1,[]))
        self.assertEqual(audit84.sign_test(1,1),1)
        self.assertEqual(audit84.sign_test(6,0),Fraction(1,32))
        self.assertEqual(r["first"]["usd"], Decimal("0.153711384"))
        self.assertEqual(r["second"]["usd"], Decimal("0.5810124"))
        scores=audit84.macro(self.panel,r["slots"])
        self.assertEqual(scores["Bird 79"],Fraction(3,10))
        self.assertEqual(sum(v>scores["Bird 79"] for v in scores.values()),23)
        self.assertEqual(max(scores.values()),Fraction(4,5))

    def test_incomplete_bounds(self):
        lo,hi=audit84.bounds(self.data,live79.VERSION)["overall"]
        self.assertEqual(lo,Fraction(3,54))
        self.assertEqual(hi,(Fraction(25,27)+Fraction(28,33))/2)
        r=audit84.paired(self.data,live79.VERSION,self.old[1:])
        self.assertEqual(r["unpaired"],[1])
        self.assertEqual(r["first"]["n"],9)
        self.assertEqual(r["second"]["n"],9)

    def test_infra_separate(self):
        events=audit84.rows("ungraded79.csv")
        self.assertEqual(audit84.incidents(self.data,live79.VERSION,events),(3,205,Decimal("0.065004316")))
        with self.assertRaises(ValueError):
            audit84.incidents(self.data,live79.VERSION,events+events)
        with self.assertRaises(ValueError):
            audit84.paired(self.data*2,live79.VERSION)
        with self.assertRaises(ValueError):
            audit84.paired([dict(self.data[0],attempt="2")],live79.VERSION)

    def test_weight_by_task_then_suite(self):
        # Same task twice, another task once, other suite once. 1/4 instead of 1/3 or 1/2.
        verdicts={"agent":{1:("pass",1),21:("pass",1),2:("fail",1),3:("fail",1)}}
        self.assertEqual(audit84.macro(verdicts,[21,1,2,3]),{"agent":Fraction(1,4)})
        for bad in ([1,1,3],[1,2],[3],[0,2,3]):
            with self.assertRaises(ValueError):
                audit84.macro(verdicts,bad)
