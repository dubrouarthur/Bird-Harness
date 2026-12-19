import unittest

from random20 import diagnostics as d, results


class Verification(unittest.TestCase):
    def setUp(self):
        self.trial = dict(slot="9", benchmark="deep-swe", status="pass")
        self.check = dict(slot="9", stop="answer", passed="5", total="5", preserved="7",
                          regressions_total="7", patch_bytes="132")

    def test_no_partial_credit(self):
        self.assertIn("9", d.validate([self.trial], [self.check]))
        for field, value in (("slot", "8"), ("patch_bytes", "0"), ("passed", "4"),
                             ("stop", "echo"), ("total", "0"), ("preserved", "6")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                d.validate([self.trial], [dict(self.check, **{field:value})])

    def test_verdict_and_stop_condition_are_independent(self):
        partial = dict(self.check, stop="no_progress", preserved="6")
        self.assertIn("9", d.validate([dict(self.trial, status="fail")], [partial]))
        with self.assertRaises(ValueError):
            d.validate([self.trial], [self.check, self.check])
        with self.assertRaises(ValueError):
            d.validate([dict(self.trial, benchmark="terminal-bench-2.1")], [self.check])
        self.assertEqual(d.validate([dict(self.trial, status="infra")], []), {})

    def test_every_registered_task_appears_exactly_once_per_version(self):
        for series, summary in results.entries():
            text = d.details(series)
            self.assertEqual(sum(r.startswith("| `") for r in text), 20)
            self.assertEqual(sum(r.count("✓ ") + r.count("× ") for r in text if r.startswith("| `")),
                             summary["overall"]["graded"])

    def test_rank_with_complete_synthetic_mixed_record(self):
        from unittest.mock import patch
        summary = {k:dict(target=1, covered=1, size=1, wins=1, graded=3, rate=1) for k in results.reference()}
        with (patch.object(results,"entries", return_value=[("35",summary)]),
              patch.object(d,"details",return_value=[])):
            self.assertEqual(results.report().count("1/26"),3)


class IncidentReceipts(unittest.TestCase):
    def setUp(self):
        self.trial = dict(slot="1", benchmark="terminal-bench-2.1", task="bn-fit-modify", attempt="1",
                          revision="a"*40, status="pass", calls="3", usd="0.04", seconds="25")
        self.original = dict(self.trial, source="original", replaced="1", status="infra", stop="budget",
                             reserved_usd="0", calls="5", usd="0.02")
        self.deadline = dict(self.trial, source="replacement", replaced="0", stop="local_deadline",
                             reserved_usd="0.17")

    def test_interrupted_replacement_is_another_incident_not_a_verdict(self):
        trial = dict(self.trial, status="infra")
        events = [self.original, dict(self.deadline, status="infra")]
        self.assertEqual(d.validate_incidents([trial], events), events)
        self.assertEqual(d.validate([trial], []), {})
        with self.assertRaises(ValueError):
            d.validate_incidents([trial], events[:1])

    def test_require_the_original_and_never_replace_a_grade(self):
        for events in ([self.deadline], [self.original, self.original],
                       [dict(self.original, status="fail")], [dict(self.original, status="pass")],
                       [dict(self.original, task="different")], [dict(self.original, reserved_usd="-1")],
                       [self.original, dict(self.deadline, usd="0")],
                       [self.original, dict(self.deadline, reserved_usd="0")]):
            with self.subTest(events=events), self.assertRaises(ValueError):
                d.validate_incidents([self.trial], events)

    def test_charge_incomplete_only_for_the_interrupted_trial(self):
        from unittest.mock import patch
        for on_trial in (True, False):
            events = ([self.original, self.deadline] if on_trial else
                      [dict(self.original, reserved_usd="0.17", stop="local_deadline")])
            d.validate_incidents([self.trial], events)
            checks = {"1":dict(passed="1", total="1", patch_bytes="",
                               stop="local_deadline" if on_trial else "answer")}
            with (patch.object(results, "read", return_value=[self.trial]),
                  patch.object(d, "read", return_value=checks),
                  patch.object(d, "incidents", return_value=events)):
                lines = d.details("35")
            text = "\n".join(lines)
            self.assertIn("0.170000000 USD", text)
            self.assertIn("Aucun classement par coût", text)
            self.assertIn("5 appels avec reçu", text)
            first = next(line for line in lines if line.startswith("| `bn-fit-modify`"))
            self.assertIn("✓ 1/1", first)
            self.assertIn("| 3 | — |" if on_trial else "| 3 | 0,04000 |", first)
