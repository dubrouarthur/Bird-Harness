import ast
import copy
import unittest

try:
    from . import transport132 as adapter
except ImportError:
    import transport132 as adapter


class Projection(unittest.TestCase):
    def packet(self, **usage):
        return {
            "choices": [
                {
                    "message": {
                        "content": None,
                        "tool_calls": [],
                        "reasoning_content": "private",
                        "function_call": {"arguments": "private"},
                    }
                }
            ],
            "usage": {
                "prompt_tokens": 640,
                "completion_tokens": 12,
                "cost": "private",
                **usage,
            },
        }

    def test_only_usage_varies(self):
        for old in (None, {}, "", 0, False, 1, {"name": "private"}):
            with self.subTest(kind=type(old)):
                raw = self.packet()
                raw["choices"][0]["message"]["function_call"] = old
                before = copy.deepcopy(raw)
                full = adapter.project132(raw, True)
                self.assertEqual(
                    full.pop("usage"), {"prompt_tokens": 640, "completion_tokens": 12}
                )
                self.assertEqual(adapter.project132(raw, False), full)
                self.assertEqual(raw, before)
                self.assertNotIn("private", repr(full))
                (choice,) = full["choices"]
                self.assertIsNone(choice["finish_reason"])
                self.assertIs(
                    choice["message"].get("function_call"),
                    None if old is None else bool(old),
                )

    def test_measured_zero_and_missing(self):
        for value in (0, 128, True, 4.1, None, "12", -2, 641):
            usage = adapter.project132(
                self.packet(prompt_tokens_details={"cached_tokens": value}), True
            )["usage"]
            self.assertEqual(
                usage.get("cached_tokens"),
                value if type(value) is int and 0 <= value <= 640 else None,
            )
        raw = self.packet(cached_tokens=0, prompt_tokens_details={"cached_tokens": 10})
        self.assertNotIn("cached_tokens", adapter.project132(raw, True)["usage"])
        for bad in (False, None, "12", -1, 123.5):
            with self.assertRaises(ValueError):
                adapter.project132(self.packet(prompt_tokens=bad), True)

    def test_requires_exactly_one_choice(self):
        for n in (0, 2):
            raw = self.packet()
            raw["choices"] *= n
            with self.assertRaises(ValueError):
                adapter.project132(raw, True)

    def test_only_replaces_known_filter(self):
        stub = "def ask(d):\n" + adapter.HISTORICAL + "\n# grader unchanged\n"
        for on in (True, False):
            new = adapter.install(stub, counters=on)
            ast.parse(new)
            self.assertTrue(new.startswith("def ask(d):\n"))
            self.assertTrue(
                new.endswith(f"return project132(d, {on})\n# grader unchanged\n")
            )
            for reject in (
                "",
                stub * 2,
                new,
                stub.replace("c=d", "c = d"),
                stub.replace("]}", "]} "),
            ):
                with self.assertRaises(ValueError):
                    adapter.install(reject, counters=on)


class Telemetry(unittest.TestCase):
    def test_action_and_receipt(self):
        import json
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "trace.json"
            unknown = {"trace_counts_unavailable": 1}
            self.assertEqual(adapter.trace_counts132(path), unknown)
            step = {
                "tool_calls": [
                    {
                        "tool_call_id": "a",
                        "function_name": "project_output",
                        "arguments": {"secret": "omit"},
                    }
                ],
                "observation": {
                    "results": [{"source_call_id": "a", "content": "omit"}]
                },
            }
            raw = {"schema_version": "ATIF-v1.8", "steps": [step]}
            path.write_text(json.dumps(raw))
            self.assertEqual(
                adapter.trace_counts132(path),
                {"trace_output_calls": 1, "trace_plan_calls": 0, "trace_run_calls": 0},
            )
            step["observation"]["results"][0]["source_call_id"] = "b"
            path.write_text(json.dumps(raw))
            self.assertEqual(adapter.trace_counts132(path), unknown)
            path.write_text("{")
            self.assertEqual(adapter.trace_counts132(path), unknown)

    def test_incomplete_launcher_refused(self):
        with self.assertRaises(ValueError):
            adapter.instrument("def ask(d):\n" + adapter.HISTORICAL)
