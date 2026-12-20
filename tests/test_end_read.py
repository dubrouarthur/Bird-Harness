"""Accept an explicit start/end pair only. Other batches remain atomic."""
import json

import pytest

from birds import standalone
from birds.harness import chatroute
from birds.parse import parse_step


def batch(*entries):
    calls = [{"function": {"name": name, "arguments": args}} for name, args in entries]
    return {"choices": [{"message": {"tool_calls": calls}, "finish_reason": "tool_calls"}]}


@pytest.mark.parametrize("first", ["start", "start_line", "from_line", "line_start"])
@pytest.mark.parametrize("bounds", [(3, 5), ("3", "5"), (3, "5"), ("3", 3)])
def test_end_alias_preserves_inclusive_lines_and_canonical_keys(first, bounds):
    start, end = bounds
    args = {"path": "target.py", first: start, "end": end}
    original = args.copy()
    cli, _, meta = standalone.decode_response(batch(("project_read", json.dumps(args))), diagnostics=True)
    assert not meta
    for raw, key in [(cli, "start"), (chatroute.call_text("project_read", args), "from_line")]:
        result, broken = parse_step(raw)
        assert not broken
        assert result["tool_calls"] == [{"name": "project_read", "arguments": {
            "path": "target.py", key: int(start), "to_line": int(end)}}]
    assert args == original


@pytest.mark.parametrize("bad", [
    {"end": 5}, {"start": 2, "end": 1}, {"start": 1, "end": 0}, {"start": 1, "end": True},
    {"start": "1", "end": "04"}, {"start": 1, "end": 3.0}, {"start": 1, "end": "-1"},
    {"start": 1, "end": 4, "to_line": 4}, {"start": 2, "end": 4, "line_end": 6},
    {"start": 2, "end": 4, "end_line": 6}, {"start": 2, "from_line": 2, "end": 4},
    {"start": 2, "end": 4, "offset": 1}, {"start": 2, "end": 4, "content": "NEVER"},
    {"start": 2, "end": 4, "extra": 1}, {"offset": 3}, {"content": "NEVER"},
])
def test_bad_bounds_reject_the_batch_including_a_valid_write_and_command(bad):
    read = {"path": "target.py", **bad}
    with pytest.raises(chatroute.InvalidRead):
        chatroute.call_text("project_read", read)
    text, _, meta = standalone.decode_response(batch(
        ("project_write", {"path": "no", "content": "NEVER"}),
        ("project_run", {"command": "NEVER"}), ("project_read", read)), diagnostics=True)
    assert not text and meta["incomplete_tool_batch"] and meta["batch_issue"]["kind"] == "read_cli"
    assert "NEVER" not in json.dumps(meta)


def test_duplicate_json_end_is_not_silently_overwritten():
    raw = '{"path":"target.py","start":2,"end":3,"end":3}'
    with pytest.raises(chatroute.InvalidArguments):
        chatroute.call_text("project_read", raw)
    text, _, meta = standalone.decode_response(batch(("project_read", raw)), diagnostics=True)
    assert not text and meta["incomplete_tool_batch"]


def test_canonical_to_line_does_not_require_a_start():
    assert chatroute.read_arguments({"path": "target", "to_line": "5"}, "start") == {
        "path": "target", "to_line": 5}
