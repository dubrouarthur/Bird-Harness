"""Cross-host read schemas, including rejection before any write."""
import json

import pytest

from birds import standalone
from birds.canvas import work
from birds.harness import chatroute
from birds.parse import parse_step


def call(args):
    return {"type": "function", "function": {"name": "project_read", "arguments": args}}


def batch(*tools):
    return {"choices": [{"message": {"tool_calls": list(tools)}, "finish_reason": "tool_calls"}]}


@pytest.mark.parametrize("start", ["start", "from_line", "line_start", "start_line"])
@pytest.mark.parametrize("end", ["to_line", "line_end", "end_line"])
@pytest.mark.parametrize("quoted", [True, False])
def test_one_exact_range(start, end, quoted):
    first, last = ("120", "122") if quoted else (120, 122)
    args = {"path": "main.py", start: first, end: last}
    text, _, issue = standalone.decode_response(batch(call(json.dumps(args))), diagnostics=True)
    assert not issue
    for raw, key in ((text, "start"), (chatroute.call_text("project_read", args), "from_line")):
        row, broken = parse_step(raw)
        assert not broken
        assert row["tool_calls"][0]["arguments"] == {"path": "main.py", key: 120, "to_line": 122}


@pytest.mark.parametrize("bad", [
    {"start": 2, "from_line": 2}, {"line_start": 3, "to_line": 2},
    {"line_end": 2, "to_line": 2}, {"start": 1.0}, {"start": False}, {"end_line": -1},
    {"start_line": 0}, {"start": "1e2"}, {"from_line": "01"}, {"line_end": "3.0"},
    {"from_line": "١"}, {"from_line": "NOT_FOR_MODEL"}, {"start": [1]},
])
def test_bad_range_prevents_unrelated_write(bad):
    read = {"path": "never.txt", **bad}
    write = {"function": {"name": "project_write", "arguments": {"path": "x", "content": "never"}}}
    text, _, issue = standalone.decode_response(batch(write, call(read)), diagnostics=True)
    assert not text and issue["incomplete_tool_batch"] and issue["batch_issue"]["kind"] == "read_cli"
    assert issue["batch_issue"]["position"] == 2
    hint = work._native_retry(issue["batch_issue"], "en")
    assert "start" in hint and "to_line" in hint and "NOT_FOR_MODEL" not in hint and "never" not in hint
    with pytest.raises(chatroute.InvalidRead):
        chatroute.call_text("project_read", read)


@pytest.mark.parametrize("bad", [{"offset": 3}, {"limit": 4}, {"path2": "A"}, {"end": 18}, {"full": True}])
def test_unrecognized_fields_not_dropped(bad):
    text, _, issue = standalone.decode_response(batch(call({"path": "a", **bad})), diagnostics=True)
    assert not text and issue["batch_issue"]["kind"] == "read_cli"
