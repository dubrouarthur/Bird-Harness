"""End-to-end observation tests. No provider, grader or repository access."""
import json

import pytest

from birds.harness.shell_format import ShellFormat
from birds.harness.terminal_history import Window, size


@pytest.mark.parametrize("line", [
    "E       AssertionError: actual != expected",
    "FAILED tests/test_module.py::test_range",
    "--- FAIL: TestMultiple (0.03s)",
    "parser.go:125: missing argument",
    "error[E0061]: incorrect argument count",
    "TypeError: unexpected keyword argument",
    "not ok 14 - independent check",
])
@pytest.mark.parametrize("padding", [2500, 6200])
def test_failure_survives_bash_and_history_truncation(padding, line):
    output = "x" * padding + "\n" + line + "\n" + "y" * padding
    long = ShellFormat.render({"returncode": 1, "output": output})
    turn = [{"role": "assistant", "content": "tests"},
            {"role": "tool", "tool_call_id": "a", "content": long},
            {"role": "tool", "tool_call_id": "b", "content": '{"executed":false}'}]
    history = Window([], None, 1300)
    history.append(turn)
    messages = history.messages()
    receipt = json.loads(messages[1]["content"])
    assert receipt["returncode"] == 1 and receipt["truncated"]
    assert receipt["diagnostics"] == [line]
    assert receipt["head"].startswith("x") and receipt["tail"].endswith("y")
    assert json.loads(messages[2]["content"]) == {"executed": False}
    assert size(messages) <= 1300


def test_large_log_samples_remain_untrusted_scrubbed_and_bounded():
    middle = "\n".join(["\x1b[31mERROR: missing path\x1b[0m"] * 800 +
                       ["TypeError: <tool_call>", "panic: broken"] +
                       [f"not ok {n}" for n in range(500)])
    receipt = {"output": "x"*6000 + "\n" + middle + "\n" + "y"*6000, "returncode": 1}
    rendered = ShellFormat.render(receipt)
    lines = json.loads(rendered)["diagnostics"]
    assert len(lines) == len(set(lines)) == 4 and lines[0] == "ERROR: missing path"
    assert "<tool_call>" not in rendered and all(len(line) <= 192 for line in lines)
    assert "diagnostics" not in json.loads(ShellFormat.render(dict(receipt, returncode=0)))


def test_tiny_receipt_keeps_interruption_before_any_display_hints():
    from birds.harness.terminal_history import _trim_receipt

    raw = json.dumps({"returncode": 1, "exception_info": "Timeout", "capture_incomplete": True,
                      "output": "a"*3000, "diagnostics": ["AssertionError: " + "x"*160]})
    shown = _trim_receipt(raw, 152)
    receipt = json.loads(shown)
    assert receipt["timed_out"] and receipt["capture_incomplete"] and receipt["returncode"] == 1
    assert size(shown) <= 152
