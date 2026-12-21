from unittest import TestCase
from xml.etree import ElementTree

from random20 import chart146, count146, tokens146


class Checks(TestCase):
    def test_usage(self):
        rows = tokens146.usage()
        self.assertEqual(
            list(tokens146.describe(count146.totals(rows, count146.LOST))),
            [
                ("bird", 1733, 152111574, 668012, 385.5),
                ("peer", 814, 83295108, 744973, 915.2),
            ],
        )
        self.assertTrue(
            all(
                r["bird_output"] * r["peer"] < r["peer_output"] * r["bird"]
                for r in rows.values()
            )
        )

    def test_chart(self):
        for en in (True, False):
            svg = chart146.render(en)
            ElementTree.fromstring(svg)
            self.assertIn("H139", svg)
            self.assertNotIn("H146", svg)
            self.assertIn("+919", svg)
            self.assertIn("814", svg)
            self.assertIn("1,733" if en else "1 733", svg)
            self.assertTrue(
                all(">" + name + "<" in svg for name in chart146.LABELS.values())
            )
