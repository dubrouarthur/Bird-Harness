"""One native envelope, with the same line semantics and pre-dispatch validation."""
import json

import pytest

from birds import standalone
from birds.harness import chatroute
from birds.parse import parse_step


@pytest.mark.parametrize("wrapper", ["arguments", "parameters", "args", "input", "params", "kwargs"])
@pytest.mark.parametrize("string", [False, True])
def test_one_unambiguous_read_envelope(wrapper, string):
    inner = {"path": "target", "start": 2, "end": 4}
    args = {wrapper: json.dumps(inner) if string else inner}
    text = chatroute.call_text("project_read", args)
    parsed, broken = parse_step(text)
    assert not broken and parsed["tool_calls"][0]["arguments"] == {"path": "target", "from_line": 2, "to_line": 4}


@pytest.mark.parametrize("bad", [
    {"args": {"path": "target", "offset": 1}},
    {"kwargs": {"path": "target", "content": "NEVER"}},
    {"parameters": '{"path":"target","start":1,"end":3,"end":4}'},
    {"args": {"args": {"path": "target", "start": 1, "end": 2}}},
    {"path": "outer", "arguments": {"path": "inner"}},
])
def test_never_recover_a_mixed_or_nested_read(bad):
    with pytest.raises(chatroute.InvalidRead):
        chatroute.call_text("project_read", bad)
    payload = {"choices": [{"message": {"tool_calls": [
        {"function": {"name": "project_write", "arguments": {"path": "no", "content": "NEVER"}}},
        {"function": {"name": "project_read", "arguments": bad}},
    ]}, "finish_reason": "tool_calls"}]}
    text, _, issue = standalone.decode_response(payload, diagnostics=True)
    assert not text and issue["incomplete_tool_batch"]
    if hasattr(chatroute, "ChatDeltas"):
        stream = chatroute.ChatDeltas(False)
        stream.feed(payload)
        assert not stream.flush_parts()[1] and stream.incomplete_calls
        assert stream.batch_issue["kind"] == "read_hosted"
        assert not stream.batch_issue.get("single_read")
