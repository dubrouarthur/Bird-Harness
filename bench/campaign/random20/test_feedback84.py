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

    def test_comparison86(self):
        from xml.etree import ElementTree as ET
        ns = {"s": "http://www.w3.org/2000/svg"}
        before, after = f.lookup_totals()
        expected = {"accepted": (64, 72), "result": (64, 70), "calls": (276, 229)}
        self.assertEqual((before["cases"], after["cases"]), (72, 72))
        for en, code in ((True, "en"), (False, "fr")):
            svg = f.lookup_chart(en)
            self.assertEqual((f.ROOT / f"comparison86-{code}.svg").read_text(encoding="utf-8"), svg)
            root = ET.fromstring(svg)
            desc = root.find("s:desc", ns).text
            self.assertIn(f"![{desc}]", "\n".join(f.overview(en, "campaign")))
            for metric, pair in expected.items():
                self.assertEqual((before[metric], after[metric]), pair)
                labels = [str(x) if metric == "calls" else f"{x}/72" for x in pair]
                self.assertIn(" → ".join(labels), desc)
                scale = max(pair) if metric == "calls" else 72
                for version, count, label in zip(("85", "86"), pair, labels, strict=True):
                    group = root.find(f".//s:g[@id='{metric}-{version}']", ns)
                    self.assertEqual([x.text for x in group.findall("s:text", ns)], ["Bird " + version, label])
                    track, bar = group.findall("s:rect", ns)
                    self.assertEqual(track.get("x"), bar.get("x"))
                    self.assertAlmostEqual(float(bar.get("width")), float(track.get("width")) * count / scale, delta=.01)

    def test_isolated_version_panels(self):
        from xml.etree import ElementTree as ET
        ns = {"s": "http://www.w3.org/2000/svg"}
        self.assertEqual(list(f.version_panels()), [
            (12, [("82", [0, 12, 12]), ("83", [3, 11, 12]), ("84", [4, 12, 12])]),
            (24, [("85", [17, 23, 24]), ("86", [24, 24, 24])]),
        ])
        for en, code in ((True, "en"), (False, "fr")):
            svg = f.version_chart(en)
            self.assertEqual((f.ROOT / f"versions-{code}.svg").read_text(encoding="utf-8"), svg)
            root = ET.fromstring(svg)
            self.assertEqual([len(x.get("points").split()) for x in root.findall(".//s:polyline", ns)], [3, 2])
            for size, panel in f.version_panels():
                for version, wins in panel:
                    label = root.find(f".//s:g[@id='version-{version}']/s:text", ns)
                    self.assertEqual(label.text, f"{sum(wins)}/{3 * size}")
            self.assertIn(f.version_description(en), "\n".join(f.history(en, "campaign")))
