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
