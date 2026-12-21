"""The fixed launch proof is a metering checkpoint only."""

import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from ovh159 import results
from random20 import collect159 as collector


class Launch(unittest.TestCase):
    def test_two_distinct_active_controllers(self):
        manifest = collector.base.parse(results.RUN.read_bytes())
        observed = collector.base.parse((results.HERE / "activation.json").read_bytes())
        delta, audit = collector.collect(observed, [], manifest)
        self.assertFalse(delta)
        self.assertFalse(audit["graded_slots"])
        self.assertEqual(len(audit["no_profile"]), 9)
        self.assertEqual(
            [(r["slot"], r["source"], r["calls"]) for r in audit["ungraded"]],
            [(14, "meter", 1), (15, "meter", 1)],
        )
        self.assertEqual(audit["ungraded_observed_nano"], 243200)

    def test_no_double_counting_of_incident(self):
        rows = results.frozen()
        lines = results.incomplete(rows)
        self.assertEqual(lines.count("| 4 | Incident | 332 | 0.210326164 |"), 1)
        self.assertFalse(any("| 4 | Partiel |" in line for line in lines))
        self.assertFalse(any(r["slot"] == 4 for r in rows))
        for r in rows:
            self.assertFalse(any(line.startswith(f"| {r['slot']} |") for line in lines))

    def test_no_artificial_point(self):
        with patch.object(results, "frozen", return_value=[]):
            svg = results.chart()
            root = ElementTree.fromstring(svg)
            self.assertEqual(len(root.findall(".//{*}circle")), 4)
            self.assertIn("0/10 verdicts communs", svg)
            self.assertIn("Verdicts indépendants en attente", results.brief(False))
            self.assertEqual(results.report().count("Sans verdict"), 11)
