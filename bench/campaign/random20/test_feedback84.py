import unittest

from random20.feedback84 import report as f


class InternalChecks(unittest.TestCase):
    def test_complete(self):
        for stage,revisions in (("replica",f.REPLICA),("pilot",f.PILOT)):
            rows=f.read(stage)
            panel=f.panel(rows,revisions)
            self.assertEqual(len(panel),36*len(revisions))
            for bad in [rows[:-1],rows+rows[:1],[dict(rows[0],calls=0)]+rows[1:],
                        [dict(rows[0],result=1,refused=1)]+rows[1:]]:
                with self.assertRaises(ValueError):
                    f.panel(bad,revisions)

    def test_regeneration(self):
        for en in (True,False):
            lines=f.brief(en,"campaign")
            self.assertEqual(len([s for s in lines if s.startswith("| 8")]),3)
            self.assertTrue(any("Hub" in s for s in lines))

    def test_git_is_separate(self):
        rows=f.read("git85")
        data=f.git_panel(rows)
        self.assertEqual(len(data),24)
        self.assertEqual(sum(r["delivered"] for r in data.values()),24)
        self.assertEqual(sum(r["result"] for r in data.values()),20)
        for bad in [rows[:-1],rows+rows[:1],[dict(rows[0],calls=19)]+rows[1:],
                    [dict(rows[0],delivered=0)]+rows[1:],
                    [dict(rows[0],stop="horizon")]+rows[1:],
                    [dict(rows[0],refused=1)]+rows[1:]]:
            with self.assertRaises(ValueError):
                f.git_panel(bad)
        for en in (True,False):
            self.assertIn("194 → 179",f.git_brief(en,"campaign"))

    def test_lookup_crossed(self):
        for name in ("lookup86", "stress86"):
            data=f.panel(f.read(name), f.PILOT)
            self.assertEqual(len(data),72)
            self.assertEqual(f.totals(data, "new")["accepted"],36)
        for en in (True,False):
            lines=f.lookup_brief(en,"campaign")
            self.assertEqual(sum("](campaign/random20/feedback84/" in l and ".csv)" in l for l in lines),4)
            self.assertTrue(any("34/36" in line for line in lines))

    def test_graph_matches_receipts(self):
        from xml.etree import ElementTree as ET
        ns = {"s":"http://www.w3.org/2000/svg"}
        for lang in ("fr","en"):
            root=ET.parse(f.ROOT/("trend-"+lang+".svg"))
            for stage,rev in (("replica",f.REPLICA),("lookup86",{"base":"85","new":"86"}),
                              ("stress86",{"base":"85","new":"86"})):
                panel=f.panel(f.read(stage),rev)
                for key,tag in rev.items():
                    t=f.totals(panel,key)
                    group=root.find(f".//s:g[@id='{stage}-{tag}']",ns)
                    dot=group.find("s:circle",ns)
                    self.assertEqual(int(dot.get("cy")),169-3*t["accepted"])
                    a,b,c=[e.text for e in group.findall("s:text",ns)]
                    self.assertEqual((int(a),b,int(c.split()[0])),(t["accepted"],"Bird "+tag,t["calls"]))
