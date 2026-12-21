"""Offline checks for read134.py. All examples are synthetic."""

import csv
import hashlib
from pathlib import Path
import unittest

from random20 import read134, study121


def observation(n, *, limit=False, partial=False, duplicate=False):
    key = "read-id"
    call = {
        "function_name": "read",
        "tool_call_id": key,
        "arguments": {"limit": n} if limit else {},
    }
    text = "".join(f"{i}: sample\n" for i in range(1, n + 1))
    text += f"{n + 1}: part" if partial else "</content>"
    result = {"source_call_id": key, "content": text}
    return {
        "tool_calls": [call],
        "observation": {"results": [result] * (2 if duplicate else 1)},
    }


class PublicReads(unittest.TestCase):
    def test_numeric_fields_only(self):
        data = read134.measure([observation(199, partial=True), observation(200, limit=True)])
        self.assertEqual(data["reads"], 2)
        self.assertEqual(data["rows"], 399)
        self.assertEqual(data["over_199"], 1)
        self.assertEqual(data["over_199_default"], 0)
        self.assertEqual(data["over_199_closed"], 1)
        self.assertTrue(all(type(v) is int for v in data.values()))

    def test_missing_repeated_or_misaligned_sources(self):
        missing = observation(300)
        missing["observation"]["results"] = []
        gap = observation(300)
        gap["observation"]["results"][0]["content"] = "23: sample\n25: sample\n"
        data = read134.measure([missing, observation(300, duplicate=True), gap])
        self.assertEqual((data["reads"], data["linked"], data["numbered"]), (3, 1, 0))

    def test_pinned_aggregate(self):
        path = Path(__file__).with_name("read134.csv")
        self.assertEqual(
            hashlib.sha256(path.read_bytes()).hexdigest(),
            "0bdd097c59625b25bb8cb9b948b28a4429878ad9b54bc09a0424b9e4dcf7fc5d",
        )
        with path.open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 33)
        self.assertEqual(len({r["sha256"] for r in rows}), 33)
        public = {r["sha256"]: r for r in study121.load() if r["harness"] == "deepseek-harness"}
        self.assertTrue(all(r["sha256"] in public for r in rows))
        first = [r for r in rows if public[r["sha256"]]["attempt"] == 1]
        for group, expected in ((rows, (33, 441, 124, 108, 29)), (first, (11, 164, 48, 40, 10))):
            self.assertEqual(
                (
                    len(group),
                    sum(int(r["reads"]) for r in group),
                    sum(int(r["over_199"]) for r in group),
                    sum(int(r["over_199_default"]) for r in group),
                    sum(int(r["over_199"]) > 0 for r in group),
                ),
                expected,
            )


class Phases(unittest.TestCase):
    def test_exact_published_counts(self):
        from random20 import phase134

        rows = list(phase134.records())
        self.assertEqual(len(rows), 66)
        with Path(__file__).with_name("phase134.csv").open() as stream:
            self.assertEqual(list(csv.reader(stream))[1:], [list(map(str, r)) for r in rows])
        for r in rows:
            self.assertEqual(sum(r[5:8]) + (r[8] or 0), r[3])

    def test_same_phase_unit_and_no_content(self):
        from random20.phase_trace134 import phase_counts134

        view = observation(300, limit=True)
        view["tool_calls"][0]["function_name"] = "project_read"
        result = view["observation"]["results"][0]
        result["content"] = "Total lines: 300\n" + result["content"].split("</content>")[0].rstrip()
        edits = {"tool_calls": [{"tool_call_id": "edit-1", "function_name": "project_edit"}],
                 "observation": {"results": [{"source_call_id": "edit-1", "content": "Error: sensitive"}]}}
        counts = phase_counts134({"steps": [view, edits]})
        self.assertEqual(counts["phase_before"]["wide"], 1)
        self.assertEqual(counts["phase_between"]["error"], 1)
        self.assertEqual(counts["phase_after"]["turns"], 0)
        self.assertNotIn("sensitive", str(counts))
        self.assertNotIn("read-id", str(counts))
        no_edit = phase_counts134({"steps": [view]})
        self.assertEqual(no_edit["phase_no_edit"], 1)
        self.assertNotIn("phase_after", no_edit)
        self.assertEqual(phase_counts134({"steps": [view, view]}), {"phase_unavailable": 1})
        self.assertEqual(phase_counts134({"steps": []}), {"phase_unavailable": 1})

    def test_single_host_instrumentation(self):
        from random20 import transport132, phase_trace134

        stub = """def go(d):
   if any(x.get('function',{}).get('name')=='project_commit' for x in data.get('tools',[])):m['submit_offered']=1
   if x:
    trajectory=P(d)/'t.json'
    m['counters']=outcome['work_counters']
""" + transport132.HISTORICAL + "\n"
        source = transport132.instrument(transport132.install(stub, counters=True))
        updated = phase_trace134.instrument(source)
        compile(updated, "<stub>", "exec")
        self.assertEqual(updated.count("counts.update(phase_counts134(trace))"), 1)
        for bad in (stub, updated, source*2):
            with self.assertRaises(ValueError):
                phase_trace134.instrument(bad)


class LocalReplay(unittest.TestCase):
    def rows(self, name):
        with Path(__file__).with_name(name).open() as stream:
            return list(csv.DictReader(stream))

    def test_scans_and_regressions(self):
        old, new = self.rows("scan133.csv"), self.rows("scan134.csv")
        keys = ("lines", "padding", "target", "bounded", "other_files")
        self.assertEqual(len(old), 17)
        self.assertEqual(len({tuple(row[k] for k in keys) for row in old}), 17)
        for a, b in zip(old, new, strict=True):
            self.assertTrue(all(a[k] == b[k] for k in keys))
        for k, expected in (("tools", (39, 32)), ("requests", (58, 51)),
                            ("compat_input", (289641, 261496)), ("restore", (0, 0))):
            self.assertEqual(tuple(sum(int(r[k]) for r in rows) for rows in (old, new)), expected)
        self.assertEqual(sum(int(a["compat_input"]) < int(b["compat_input"]) for a, b in zip(old, new)), 4)

    def test_duplicate_selection(self):
        old, new = self.rows("line134.csv"), self.rows("line135.csv")
        self.assertEqual(len(old), 22)
        self.assertEqual(len({(r["separator"], r["line_ending"]) for r in new}), 22)
        for a, b in zip(old, new, strict=True):
            self.assertTrue(all(a[k] == b[k] for k in ("separator", "line_ending")))
            self.assertEqual(a["actually_changed"], "first" if a["separator"] in ("U+0020", "U+0009") else "second")
            self.assertEqual(b["actually_changed"], "first")
