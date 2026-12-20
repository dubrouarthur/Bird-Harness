"""Recompute the offline transport measurements without access to any prompts."""
import csv
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent


def rows(file):
    with (ROOT / file).open(encoding="utf-8", newline="") as source:
        return [{k: int(v) if k != "mode" else v for k, v in r.items()} for r in csv.DictReader(source)]


class ReadIndexTest(unittest.TestCase):
    def test_matched_sends(self):
        modes = rows("read-index.csv")
        sends = rows("read-sends.csv")
        self.assertEqual(len(modes), 5)
        self.assertEqual(len(sends), 444)
        self.assertEqual({m["mode"] for m in modes}, {"short", "long", "default", "tight", "oversized"})
        for m in modes:
            part = [s for s in sends if s["mode"] == m["mode"]]
            self.assertEqual([s["call"] for s in part], list(range(1, m["sends"] + 1)))
            self.assertEqual(m["committed"], int(m["mode"] != "oversized"))
            self.assertEqual(m["summaries"], sum(s["summary"] for s in part))
            self.assertEqual(bool(part), bool(m["committed"]))
            for key in ("paths", "indexed", "tokens69", "tokens70", "bytes69", "bytes70"):
                self.assertEqual(sum(s[key] for s in part), m[key])
        for s in sends:
            self.assertTrue(0 <= s["indexed"] <= s["paths"] <= s["reads"] <= 100)
            self.assertEqual(s["indexed"] % 8, 0)
            self.assertLessEqual(s["tokens70"], s["tokens69"])
            self.assertEqual(s["bytes70"] < s["bytes69"], bool(s["indexed"]))
            if s["indexed"]:
                self.assertLess(s["tokens70"], s["tokens69"])
        self.assertEqual(sum(s["indexed"] > 0 for s in sends), 224)
        self.assertEqual(sum(s["tokens69"] - s["tokens70"] for s in sends if not s["indexed"]), 2)
        self.assertEqual([sum(s[k] for s in sends) for k in
                          ("paths", "indexed", "tokens69", "tokens70", "bytes69", "bytes70")],
                         [11372, 6448, 4781620, 4437454, 14484052, 12750458])
