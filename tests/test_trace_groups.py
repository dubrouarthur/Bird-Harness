"""Model turns and executed actions are different quantities. No provider or shell."""
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from birds import standalone as b
from birds.standalone_trace import Trajectory


def fixture(monkeypatch, path):
    sent, tool_calls, snapshots = [], [], []

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "before"}
        if kind == "git_receipt":
            return {"head": "before", "status": "clean", "oid": "a" * 40, "branch": "main", "changed": False}
        assert kind == "project_read"
        if path:
            snapshots.append(json.loads(path.read_bytes()))
        tool_calls.append(args["path"])
        return {"head": "before", "output": "contents " + args["path"]}

    def send(payload, timeout):
        sent.append(payload)
        n = len(sent)
        if n <= 3:
            names = {1: ["invalid", "never"], 2: ["a", "b", "c"], 3: ["d", "e"]}[n]
            calls = [
                {"id": "ignore-provider-id-" + name, "type": "function",
                 "function": {"name": "project_read", "arguments": {} if name == "invalid" else {"path": name}}}
                for name in names
            ]
            return {"choices": [{"message": {"tool_calls": calls, "reasoning_content": "ignore-private"},
                                 "finish_reason": "tool_calls"}]}
        assert n < 8
        return {"choices": [{"message": {"content": "Still incomplete."}, "finish_reason": "stop"}]}

    monkeypatch.setattr(b.Project, "rpc", rpc)
    result = b.session("Fix the defect and commit your changes.", model="fixture", effort="high", prefix=[],
                       transport=send, external_limits=True, trajectory=path)
    assert tool_calls == list("abcde")
    assert result["provider_requests"] == len(sent) >= 4
    assert result["calls"] == 5
    return result, snapshots


def test_native_groups(tmp_path, monkeypatch):
    path = tmp_path / "trace.json"
    result, snapshots = fixture(monkeypatch, path)
    raw = path.read_text()
    assert not any(word in raw for word in ("ignore-provider-id", "ignore-private", "never"))
    t = json.loads(raw)
    assert t["agent"]["version"] == b.VERSION
    assert t["extra"] == {"provider_requests": result["provider_requests"]}
    assert [s["step_id"] for s in t["steps"]] == [1, 2, 3, 4]
    groups = t["steps"][1:-1]
    assert [s["extra"] for s in groups] == [{"provider_request": 2}, {"provider_request": 3}]
    assert [len(s["tool_calls"]) for s in groups] == [3, 2]
    all_ids = []
    for group in groups:
        calls = group["tool_calls"]
        results = group["observation"]["results"]
        ids = [c["tool_call_id"] for c in calls]
        assert [r["source_call_id"] for r in results] == ids
        assert [r["content"] for r in results] == ["contents " + c["arguments"]["path"] for c in calls]
        all_ids.extend(ids)
    assert len(set(all_ids)) == 5
    # Even during a group every completed action survives a hard exit.
    assert [[len(s["tool_calls"]) for s in snap["steps"][1:]] for snap in snapshots] == [
        [], [1], [2], [3], [3, 1],
    ]


def test_no_trace_same_contract(monkeypatch):
    fixture(monkeypatch, None)


def test_grouped_harbor_interoperability(tmp_path, monkeypatch):
    harbor = pytest.importorskip("harbor.models.trajectories").Trajectory
    path = tmp_path / "trace.json"
    _, snapshots = fixture(monkeypatch, path)
    for t in [*snapshots, json.loads(path.read_bytes())]:
        assert harbor.model_validate(t).to_json_dict() == t


def test_mixed_and_automatic_dispatch(tmp_path):
    path = tmp_path / "trace.json"
    records = Trajectory(path, "task", "fixture")
    records.begin_request(1)
    records.expect_tools(["project_read", "project_run"])
    for tool in ("project_read", "project_run", "project_run"):
        records.append({"tool": tool, "arguments": {}, "result": "ok"})
    records.begin_request(2)
    records.expect_tools(["project_read"] * 3)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(records.append, [{"tool": "project_read", "arguments": {}, "result": str(i)}
                                      for i in range(3)]))
    records.append({"answer": "done"})
    steps = json.loads(path.read_text())["steps"][1:-1]
    assert [s.get("extra") for s in steps] == [{"provider_request": 1}, None, {"provider_request": 2}]
    assert [len(s["tool_calls"]) for s in steps] == [2, 1, 3]
    assert len(records) == 7
    with pytest.raises(ValueError):
        records.begin_request(3)
