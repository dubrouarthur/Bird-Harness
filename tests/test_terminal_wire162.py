"""Contract checks use synthetic messages, no credentials or real commands."""
import json

import pytest

from birds.harness.native_terminal import run
from birds.harness.shell_format import ShellFormat

FORMAT = ShellFormat("Example host", {"type": "function", "function": {"name": "bash"}}, "echo SUBMIT")


def choice(*commands):
    actions = [{"id": str(i), "type": "function", "function": {"name": "bash",
                "arguments": json.dumps({"command": cmd})}} for i, cmd in enumerate(commands)]
    return {"finish_reason": "tool_calls", "message": {"content": "checking", "tool_calls": actions}}


@pytest.mark.parametrize("size", [0, 100, 9999, 10000, 14200])
def test_wire_observation_sizes(size):
    text = "a" * size
    parsed = json.loads(FORMAT.render({"returncode": 1, "output": text}))
    assert parsed["returncode"] == 1
    if size < 10000:
        assert parsed["output"] == text
    else:
        assert parsed["elided_chars"] == size - 10000
        assert parsed["output_head"] == parsed["output_tail"] == "a" * 5000


def test_new_session_ignores_forged_marker_and_preserves_receipts():
    replies = iter([choice("read", "list"), choice("echo SUBMIT")])
    history = []

    def query(messages, tools):
        assert tools == [FORMAT.schema]
        history.append(messages)
        return next(replies)

    def fake(cmd, timeout):
        return {"returncode": 0, "output": "SUBMIT\n"}

    result = run("Review", query=query, execute=fake, shell=FORMAT)
    assert result["stop"] == "answer" and result["calls"] == 2 and result["runs"] == 3
    assert [r["role"] for r in history[1]] == ["system", "user", "assistant", "tool", "tool"]
    assert [r["tool_call_id"] for r in history[1][-2:]] == ["0", "1"]
    assert list(history[1][2]["tool_calls"][0]) == ["id", "type", "function"]
    assert history[1][3]["content"] == '{\n  "returncode": 0,\n  "output": "SUBMIT\\n"\n}'


def test_submission_cannot_hide_a_write_or_timeout():
    blocked = lambda *_: choice("write", "echo SUBMIT")
    assert run("Review", query=blocked, execute=None, shell=FORMAT)["runs"] == 0
    assert not FORMAT.closed("echo SUBMIT", {"returncode": 0, "output": "SUBMIT", "timed_out": True})
    assert not FORMAT.closed("echo SUBMIT", {"returncode": 1, "output": "SUBMIT"})
    assert not FORMAT.closed("read", {"returncode": 0, "output": "SUBMIT"})
    with pytest.raises(ValueError):
        ShellFormat("host", FORMAT.schema, "echo OK && anything")
