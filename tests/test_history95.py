"""Long repository turns should retain the evidence that supports the next edit."""
import hashlib
import json

import pytest

from birds import standalone as cli
from birds.canvas import work


@pytest.mark.parametrize("window, cap, expected", [
    (1048576, 393216, 524083),
    (131072, 16384, 91545),
    (131072, 131072, 12000),
    (8192, 1024, 12000),
])
def test_sizing(window, cap, expected):
    assert work.intact_history_budget(window, cap) == expected


@pytest.mark.parametrize("mode", ["large", "ordinary", "small", "unknown", "pressure"])
def test_source_retention_does_not_change_permissions_or_pairing(monkeypatch, mode):
    prefix = [] if mode == "ordinary" else ["env"]
    window = {"small": 65536, "pressure": 131072}.get(mode, 1048576)
    count = 64 if mode == "pressure" else 14
    n = 0
    payloads = []
    sha = "a"*40
    ref = hashlib.sha256(b"main").hexdigest()
    bodies = ["\n".join(f"{i}-{j} "+ ("a"*74) for j in range(120)) for i in range(count)]
    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "before"}
        if kind == "git_receipt":
            return dict(head="before", status="clean", oid=sha, branch="main",
                        ref=ref, branches={ref:sha}, changed=False)
        assert kind == "project_read"
        rows = bodies[int(args["path"].split(".")[0])].splitlines()
        return dict(head="before", output="Total lines: 120\n" +
                    "\n".join(f"{j}: {s}" for j,s in enumerate(rows,1)))

    def send(payload, timeout):
        nonlocal n
        n += 1
        pending = []
        for message in payload["messages"]:
            if message["role"] == "tool":
                assert pending.pop(0) == message["tool_call_id"]
            else:
                assert not pending
                pending = [c["id"] for c in message.get("tool_calls", ())]
        assert not pending
        payloads.append(json.dumps(payload["messages"]))
        if n>count or not payload.get("tools"):
            return dict(choices=[dict(message=dict(content="Review."), finish_reason="stop")])
        call = dict(type="function", id=f"op{n}", function=dict(name="project_read",
                    arguments={"path":f"{n-1}.py"}))
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])

    monkeypatch.setattr(cli.Project,"rpc",rpc)
    task = "Fix calc on a new branch from main and commit your changes."
    if mode == "unknown":
        task = task.replace("from main", "from source")
    result = cli.session(task, model="fixture", effort="high", transport=send, external_limits=True,
                         max_output_tokens=8192, prefix=prefix, context_window=window)
    assert n >= count+1
    assert result["outstanding"] and result["work_counters"]["writes"] == 0
    assert all(task in t for t in payloads)
    if mode == "large":
        assert result["work_counters"]["microcompactions"] == 0
        assert all("0-10 aaaaaa" in s for s in payloads[1:])
    else:
        assert result["work_counters"]["microcompactions"] > 0
