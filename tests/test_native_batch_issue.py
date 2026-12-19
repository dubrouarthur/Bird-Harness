"""Malformed native calls. All transports and provider replies are local fixtures."""
import json

import httpx
import pytest

from birds import standalone as runner
from birds.canvas import work

MARKER = "SYNTHETIC_DO_NOT_ECHO"


def response(*args, prose=None):
    calls = [{"function": {"name": "project_write", "arguments": a}} for a in args]
    message = {"content": prose, "tool_calls": calls}
    return {"choices": [{"message": message, "finish_reason": "tool_calls"}]}


@pytest.mark.parametrize("bad,expected", [
    (response(prose=MARKER), "returned none"),
    (response({"path": MARKER}), "Required field 'content'"),
    (response({"path": MARKER, "content": 9}), "tool schema"),
    (response({"path": "p", "content": "s", MARKER: True}), "tool schema"),
    (response('{"path":"p","content":"SYNTHETIC_DO_NOT_ECHO",}'), "valid JSON"),
    (response('{"path":"p","path":"SYNTHETIC_DO_NOT_ECHO","content":"c"}'), "unique keys"),
    (response({"path": MARKER, "content": "s"}, {"content": "s"}), "Call 2 rejected"),
])
def test_one_corrective_turn_and_no_replay(monkeypatch, bad, expected):
    writes, requests = [], []
    check = response({"command": "test -e before && test -e after"})
    check["choices"][0]["message"]["tool_calls"][0]["function"]["name"] = "project_run"
    answers = iter([
        response({"path": "before", "content": "one"}),
        bad,
        response({"path": "after", "content": "two"}),
        check,
        {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]},
    ])

    def rpc(self, kind, args):
        if kind == "project_write":
            writes.append(args["path"])
        return {"head": str(len(writes)), "output": "saved", "exit": 0, "timed_out": False}

    def send(payload, timeout):
        requests.append(payload)
        return next(answers)

    monkeypatch.setattr(runner.Project, "rpc", rpc)
    out = runner.session("Create the two files.", model="fixture", effort="high", prefix=[], transport=send)
    assert out["stop"] == "answer" and len(requests) == 5
    assert writes == ["before", "after"]
    assert expected in requests[2]["messages"][-1]["content"]
    assert MARKER not in json.dumps([requests, out])


def test_repeated_rejection_is_never_an_empty_success(monkeypatch):
    requests, actions = [], []

    def rpc(self, kind, args):
        actions.append(kind)
        return {"head": "base"}

    def send(payload, timeout):
        requests.append(payload)
        assert len(requests) <= 2
        return response(prose=MARKER)

    monkeypatch.setattr(runner.Project, "rpc", rpc)
    out = runner.session("Check this project.", model="fixture", effort="high", prefix=[], transport=send)
    assert out["stop"] == "empty_output" and out["answer"]
    assert len(requests) == 2 and actions == ["head"]
    assert MARKER not in json.dumps([requests, out])


@pytest.mark.parametrize("issue", [
    MARKER, {"kind": MARKER, "position": 1}, {"kind": "schema", "position": MARKER},
    {"kind": "schema", "position": 2, "missing": MARKER}, {"kind": "arguments", "position": True},
])
def test_retry_note_has_a_closed_vocabulary(issue):
    for lang in ("fr", "en"):
        assert MARKER not in work._native_retry(issue, lang)
