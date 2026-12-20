"""Old terminal read stubs can be indexed while keeping every native receipt."""

import json

import pytest

from birds import standalone as cli
from birds.canvas import work
from birds.harness import guard


@pytest.mark.parametrize("mode", ["external", "local", "diagnostic", "range", "hidden", "tainted"])
def test_terminal_index_preserves_receipts(monkeypatch, tmp_path, mode):
    names = [f"file{i}.py" for i in range(13)]
    if mode == "hidden":
        names[3] = ".private"
    sent = []
    original = work.Loop.run

    def start(self, *args, **kwargs):
        if mode == "tainted":
            self.policy.tainted = True
        return original(self, *args, **kwargs)

    def rpc(self, name, args):
        if name == "head":
            return {"head": "fixed"}
        assert name == "project_read"
        text = f"Total lines: 30\n" + "\n".join(f"{n}: data for {args['path']}" for n in range(1, 31))
        if mode == "diagnostic" and args["path"] == names[3]:
            text += "\nError: Important failure"
        return {"head": "fixed", "output": text}

    def send(payload, timeout):
        i = len(sent)
        sent.append(payload["messages"])
        if i >= len(names):
            return {"choices": [{"message": {"content": "Inspected."}, "finish_reason": "stop"}]}
        args = {"path": names[i]}
        if mode == "range" and i == 3:
            args["to_line"] = 30
        fn = {"type": "function", "id": f"id{i}", "function": {"name": "project_read", "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [fn]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    monkeypatch.setattr(work.Loop, "run", start)
    monkeypatch.setattr(work, "EARLY_COMPACT_TOKENS", 100)
    trace = tmp_path / "trace.json"
    out = cli.session("Inspect the files.", model="fixture", effort="high", prefix=[], transport=send,
                      trajectory=trace, external_limits=mode != "local")
    assert out["calls"] == len(names) and len(sent) == len(names) + 1
    receipts = [step["observation"]["results"][0]["content"] for step in json.loads(trace.read_text())["steps"]
                if "observation" in step]
    assert len(receipts) == len(names) and "30: data for file0.py" in receipts[0]
    index = [m["content"] for m in sent[-1] if m.get("content", "").startswith(work._READ_INDEX)]
    recent = [m["content"] for m in sent[-1] if m["role"] == "tool"]
    assert recent[-5:] == [guard.wrap_untrusted(r, "en") for r in receipts[-5:]]
    if mode == "external":
        assert len(index) == 1 and len(recent) == 5
        assert json.loads(index[0].removeprefix(work._READ_INDEX)) == [[path, 30] for path in names[:8]]
        assert work._READ_INDEX not in repr(sent[-2])
    else:
        assert not index and len(recent) == len(names)
        if mode == "diagnostic":
            assert "Important failure" in recent[3]
