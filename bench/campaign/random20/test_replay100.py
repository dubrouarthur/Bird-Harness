"""Cross-check aggregates without credentials, network or access to task contents."""

from collections import Counter
import unittest

try:
    from . import phases100 as phases
except ImportError:
    import phases100 as phases

pinned = phases.p.pinned
KEY = ("harness", "slot", "attempt")


def index(rows):
    by_key = {tuple(r[k] for k in (*KEY, "pair")): r for r in rows}
    if len(by_key) != len(rows):
        raise ValueError("duplicate pair")
    return by_key


class PublicTraces(unittest.TestCase):
    def test_leaders(self):
        rows = pinned(
            "models100.csv",
            "35550a68c15c723f18584cb23d5877b772f2191d8bcb67e555c2f6e83c02d3d3",
        )
        panel = phases.read()
        shared = {r["sha256"] for r in panel}
        ids = {r["sha256"] for r in rows}
        self.assertEqual(
            (len(rows), len(ids), len(ids & shared), len(ids | shared)),
            (264, 264, 33, 528),
        )
        self.assertEqual(len({r["model"] for r in rows}), 6)
        slots = {(r["slot"], r["attempt"]) for r in panel}
        arms = {(r["model"], r["effort"]) for r in rows}
        self.assertEqual(len(arms), 8)
        for arm in arms:
            batch = [r for r in rows if (r["model"], r["effort"]) == arm]
            self.assertEqual({(r["slot"], r["attempt"]) for r in batch}, slots)
            self.assertEqual(len({r["harness"] for r in batch}), 1)
        go = [r for r in rows if r["slot"] == "19"]
        self.assertEqual(
            Counter((r["verdict"], int(r["go_test"]) > 0) for r in go),
            {("pass", True): 22, ("fail", False): 1, ("fail", True): 1},
        )
        go = [r for r in panel if r["slot"] == "19"]
        self.assertEqual(sum(bool(int(r["go_test"])) for r in go), 27)

    def test_proposals(self):
        a = index(
            pinned(
                "rpv99.csv",
                "2ce52f78c2f9396f323b77d88ea7359e7e33bbac7b10037ab3a44deccc8c4c20",
            )
        )
        b = index(
            pinned(
                "rpv100.csv",
                "82c30e7bf79d2870b8999c8ff5e96212cb3fd81fb94ace32affa3640018727cf",
            )
        )
        matches = index(
            pinned(
                "matches100.csv",
                "07f0132e275eab6c850cb69dfc7228522f8326c04d4c3d290e9f1a9b614aa858",
            )
        )
        expected = {
            tuple(r[k] for k in KEY) + (str(i),)
            for r in phases.read()
            for i in range(1, int(r["explicit_pairs"]) + 1)
        }
        self.assertEqual(set(a), expected)
        self.assertEqual(set(b), expected)
        self.assertEqual(len(expected), 818)
        self.assertTrue(all(a[k]["same"] == b[k]["same"] for k in expected))
        self.assertFalse(
            any("admitted" in (r["literal"], r["relative"]) for r in a.values())
        )
        self.assertEqual(
            Counter((r["same"], r["literal"], r["relative"]) for r in b.values()),
            {
                ("1", "group", "admitted"): 524,
                ("1", "admitted", "admitted"): 17,
                ("1", "group", "group"): 1,
                ("1", "format", "format"): 53,
                ("0", "format", "format"): 60,
                ("0", "group", "group"): 163,
            },
        )
        self.assertEqual(set(matches), {k for k in b if b[k]["relative"] == "admitted"})
        self.assertEqual(len({k[:3] for k in matches}), 123)
        self.assertEqual(
            Counter((r["first_observed"], r["comparison"]) for r in matches.values()),
            {
                ("1", "equal"): 197,
                ("1", "neither"): 9,
                ("1", "serial_only"): 1,
                ("1", "no_source"): 1,
                ("0", "equal"): 131,
                ("0", "neither"): 66,
                ("0", "no_source"): 136,
            },
        )

    def test_go_observations(self):
        rows = pinned(
            "go102.csv",
            "04665ab08dcde2bd8762c8e08748849b8b56d12870c91e318e62cca4c423eaab",
        )
        traces = [r for r in phases.read() if r["slot"] == "19"]
        self.assertEqual(len(rows), 199)
        self.assertEqual(
            Counter((r["linked"], r["signal"]) for r in rows),
            {
                ("0", "unknown"): 19,
                ("1", "unknown"): 51,
                ("1", "fail"): 54,
                ("1", "ok"): 75,
            },
        )
        self.assertEqual(sum(int(r["repeated"]) for r in rows), 7)
        matched = Counter()
        recovered = Counter()
        for row in traces:
            tests = [
                r
                for r in rows
                if (r["harness"], r["attempt"]) == (row["harness"], row["attempt"])
            ]
            self.assertEqual(len(tests), int(row["go_test"]))
            failed = [r for r in tests if r["signal"] == "fail"]
            if failed:
                self.assertTrue(
                    any(
                        int(r["turn"])
                        < int(r["next_edit"])
                        < int(r["next_test_after_edit"])
                        and r["later_ok_after_edit"] == "1"
                        for r in failed
                    )
                )
                recovered[row["verdict"]] += 1
                if any(int(r["same_after_edit"]) for r in failed):
                    self.assertTrue(any(int(r["same_ok_after_edit"]) for r in failed))
                    matched[row["verdict"]] += 1
        self.assertEqual(recovered, {"pass": 15, "fail": 2})
        self.assertEqual(matched, {"pass": 6})

    def test_graph(self):
        from pathlib import Path
        import xml.etree.ElementTree as ET

        try:
            from . import graph102
        except ImportError:
            import graph102
        expected = graph102.render()
        self.assertEqual(
            Path(graph102.__file__).with_name("go102.svg").read_text(), expected
        )
        svg = ET.fromstring(expected)
        texts = [e.text for e in svg.iter("{http://www.w3.org/2000/svg}text")]
        self.assertEqual(texts.count("Bird 100"), 1)
        self.assertEqual(texts.count("DeepSeek Harness"), 1)
        self.assertEqual(
            texts.count("Réussi") + texts.count("Échec"),
            9
            + sum(19 in data for v, data in phases.p.experiments().items() if v >= 99),
        )

    def test_offsets(self):
        rows = pinned(
            "offsets104.csv",
            "bf9bdc04bd21026442c00ec42ddeff5f6058de73f57d8d6c4ad663f34d4b0adf",
        )
        cohorts = {
            "deepseek-harness": (441, 171, 0, 175),
            "qwen-code": (1133, 550, 35, 583),
            "claude-code": (684, 271, 0, 272),
        }
        self.assertEqual(len(rows), 99)
        expected = {
            tuple(r[k] for k in KEY) for r in phases.read() if r["harness"] in cohorts
        }
        self.assertEqual(expected, {tuple(r[k] for k in KEY) for r in rows})
        for h, counts in cohorts.items():
            batch = [r for r in rows if r["harness"] == h]
            self.assertEqual(
                tuple(
                    sum(int(r[k]) for r in batch)
                    for k in ("reads", "offset", "offset_zero", "limit")
                ),
                counts,
            )
        zeros = [r for r in rows if int(r["offset_zero"])]
        self.assertEqual((len(zeros), len({r["slot"] for r in zeros})), (15, 9))
