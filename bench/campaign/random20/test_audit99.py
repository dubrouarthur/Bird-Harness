"""Offline integrity checks for the environment and difficulty audit."""
import itertools
import json
import unittest

try:
    from . import audit99 as audit
except ImportError:
    import audit99 as audit


class DeepAudit(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((audit.HERE / "probes99.json").read_text())

    def test_population_aligned_to_all_repetitions(self):
        dist = audit.difficulty()
        self.assertEqual(sum(map(sum, dist.values())), 4211)
        self.assertEqual(sum(sum(dist[name]) for name in audit.SLOTS.values()), 437)
        self.assertEqual(audit.interval([sum(x) for x in dist.values()], 11), (302, 553))

    def test_exact_draw_with_repeated_values(self):
        scores = [2, 1, 0, 0, 0, 2, 5, 1, 1, 1, 1]
        draws = sorted(map(sum, itertools.combinations(scores, 4)))
        self.assertEqual(audit.interval(scores, 4), (draws[8], draws[321]))
        self.assertEqual(audit.interval(scores, 11), (sum(scores),)*2)

    def test_refuse_duplicate_slot(self):
        audit.validate(self.rows)
        with self.assertRaises(ValueError):
            audit.validate(self.rows[:-1]+self.rows[:1])

    def test_refuse_mismatched_collector(self):
        self.rows[0]["copy"]["collect_match"] = False
        with self.assertRaises(ValueError):
            audit.validate(self.rows)

    def test_wrong_import(self):
        next(r for r in self.rows if r["copy"]["slot"] == 15)["copy"]["pytest_module"] = "image"
        with self.assertRaises(ValueError):
            audit.validate(self.rows)

    def test_incomplete_plan_fails_before_network(self):
        with self.assertRaises(ValueError):
            audit.controls79.reference({}, None, all_deep=True)

    def test_graph_uses_frozen_receipts(self):
        from xml.etree import ElementTree
        try:
            from . import graph99
        except ImportError:
            import graph99
        rendered = graph99.render()
        ElementTree.fromstring(rendered)
        self.assertEqual(rendered, (audit.HERE / "delivery99.svg").read_text())
        self.assertIn("2062/2976", rendered)

    def test_calls_are_paired(self):
        try:
            from . import calls99
        except ImportError:
            import calls99
        data = (audit.HERE / "calls99.csv").read_text()
        rows = list(calls99.summary(data))
        self.assertEqual([r[2] for r in rows], [389, 411, 272, 306, 1084, 1123])
        self.assertEqual([r[-1] for r in rows], [851, 1244, 664, 1657, 318, 247])
        for v, row in zip((96, 97), rows[-2:]):
            arm = audit.paired88.experiments()[v]
            self.assertEqual(row[3:5], tuple(sum(arm[i][k] for i in calls99.PANEL)
                                                   for k in ("input", "output")))

    def test_synthetic_metadata_has_no_payload(self):
        rows = json.loads((audit.HERE / "route99.json").read_text())
        self.assertEqual(len(rows), 12)
        self.assertEqual({(r["name"], r["effort"], r["repeat"]) for r in rows},
                         set(itertools.product(("counter", "queue", "scan"), ("low", "high"), range(2))))
        for r in rows:
            self.assertEqual(set(r), {"name", "effort", "repeat", "correct", "cost", "output",
                                      "reasoning_tokens", "stop"})
            self.assertTrue(r["stop"] and 0 <= r["reasoning_tokens"] <= r["output"])
        for level, total in [("low", 3752), ("high", 9225)]:
            self.assertEqual(sum(r["reasoning_tokens"] for r in rows if r["effort"] == level), total)
