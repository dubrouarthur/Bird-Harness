"""Verify read dispatch using real executor starts and a scripted chat transport."""

import json
import threading
from collections import Counter

import pytest

from birds import standalone as cli
from birds.harness import guard


@pytest.mark.parametrize("fail_at", [None, 1, 2, 3, "unexpected"])
@pytest.mark.parametrize("bad_file", [None, "b"])
def test_worker_exhaustion_preserves_each_read_once(monkeypatch, fail_at, bad_file):
    original = threading.Thread.start
    starts = []
    observed = []
    messages = []
    names = ("a", "b", "c")

    def start(thread, *args, **kwargs):
        if thread.name.startswith("ThreadPoolExecutor"):
            starts.append(thread.name)
            if fail_at == "unexpected":
                raise RuntimeError("unrelated pool error")
            if len(starts) == fail_at:
                raise RuntimeError("can't start new thread")
        return original(thread, *args, **kwargs)

    def rpc(self, name, args):
        if name == "head":
            return {"head": "before"}
        assert name == "project_read"
        path = args["path"]
        observed.append(path)
        if path == bad_file:
            raise guard.ToolError("synthetic read failed")
        return {"output": "contents-" + path, "head": "before"}

    def send(payload, timeout):
        messages.append(payload["messages"])
        if len(messages) == 1:
            calls = [
                {"id": key, "type": "function",
                 "function": {"name": "project_read", "arguments": json.dumps({"path": key})}}
                for key in names
            ]
            return {"choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": calls}}]}
        return {"choices": [{"finish_reason": "stop", "message": {"content": "Inspection complete."}}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    monkeypatch.setattr(threading.Thread, "start", start)
    if fail_at == "unexpected":
        with pytest.raises(RuntimeError, match="unrelated pool error"):
            cli.session("Inspect the three files.", model="fixture", effort="high", prefix=[], transport=send)
        assert not observed
        return
    cli.session("Inspect the three files.", model="fixture", effort="high", prefix=[], transport=send)
    assert len(starts) == (3 if fail_at is None else fail_at)
    assert Counter(observed) == Counter(names)
    if fail_at:
        assert observed == list(names)
    replies = [m["content"] for m in messages[1] if m["role"] == "tool"]
    assert len(replies) == 3
    for path, reply in zip(names, replies, strict=True):
        assert ("synthetic read failed" if path == bad_file else "contents-" + path) in reply
