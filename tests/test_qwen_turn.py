"""Synthetic tool metadata, never real model completions."""
import copy
import json

import pytest

from birds import standalone
from birds.harness.qwen_turn import MODEL, QwenTurn


def payload():
    return dict(model=MODEL, reasoning_effort="high", tools=[{"type": "function"}],
                messages=[{"role": "user", "content": "Read"}])


def turn(cid="server"):
    return {"role": "assistant", "content": "", "tool_calls": [
        {"id": cid, "type": "function", "function": {"name": "project_read", "arguments": '{"path":"f"}'}}]}


def result(i=1):
    return [turn(f"bird_{i}_0"), dict(role="tool", tool_call_id=f"bird_{i}_0", content="ok")]


def reply(**kwargs):
    return dict(model=MODEL.split(":")[0], choices=[dict(finish_reason="tool_calls", message=dict(turn(), **kwargs))])


def probe(**kwargs):
    seen = []

    def send(data, timeout):
        seen.append(copy.deepcopy(data))
        return reply(**kwargs)

    return QwenTurn(send), seen


@pytest.mark.parametrize("key", ["reasoning", "reasoning_content"])
def test_matches_verbatim_call_and_prefix_only(key):
    send, seen = probe(**{key:"fake_state"})
    data = payload()
    send(data, None)
    data["messages"] += result()
    original = copy.deepcopy(data)
    send(data, None)
    assert data == original
    assert "fake_state" not in json.dumps(data)
    assert seen[-1]["messages"][1]["reasoning_content"] == "fake_state"
    assert seen[-1]["messages"][2] == data["messages"][2]
    send.clear()
    assert send._pairs == {} and send._pending is None
    send(data, None)
    assert "fake_state" not in json.dumps(seen[-1])


@pytest.mark.parametrize("event", ["user", "id", "missing", "edit", "extra", "summary", "oversize", "duplicate"])
def test_unrelated_or_mutated_history_cannot_trigger_replay(event):
    send, seen = probe(reasoning="synthetic_only")
    data = payload()
    send(data, None)
    m = data["messages"]
    m += result()
    if event == "user":
        m[0]["content"] = "Read 2"
    if event == "id":
        m[-1]["tool_call_id"] = "bad"
    if event == "missing":
        m.pop()
    if event == "edit":
        m[1]["tool_calls"][0]["function"]["name"] = "project_edit"
    if event == "extra":
        m.append(dict(role="user",content="New turn"))
    if event == "summary":
        del data["tools"]
    if event == "oversize":
        m[-1]["content"] = "a"*600000
    if event == "duplicate":
        m[1]["tool_calls"][0]["function"]["arguments"] = '{"path":"a","path":"f"}'
    send(data,None)
    assert "synthetic_only" not in json.dumps(seen[-1])


@pytest.mark.parametrize("kwargs", [dict(reasoning="A",reasoning_content="B"),dict(reasoning="x"*65537),
                                    dict(reasoning={}),dict(reasoning="")])
def test_bad_state(kwargs):
    send, seen = probe(**kwargs)
    data = payload()
    send(data, None)
    data["messages"] += result()
    send(data, None)
    assert not send._pairs and not send._pending


def test_changed_backend_and_exception_close_context():
    send, seen = probe(reasoning="v")
    d = payload()
    send(d, None)
    with pytest.raises(ValueError):
        send(dict(d,model="elsewhere"),None)
    assert len(seen)==1 and not send._pending
    send(d,None)
    send._send = lambda *a: 1/0
    with pytest.raises(ZeroDivisionError):
        send(d,None)
    assert not send._pending


def test_older_observations_cannot_survive_compaction():
    send, seen = probe(reasoning="v")
    d = payload()
    for i in range(1,5):
        send(d,None)
        d["messages"] += result(i)
    assert len(send._pairs)==3
    d["messages"][2]["content"]="cleared"
    send(d,None)
    assert not send._pairs
    assert all("reasoning_content" not in m for m in seen[-1]["messages"])


def test_memory_is_bounded():
    send, seen = probe(reasoning="s"*20000)
    d = payload()
    for i in range(1,8):
        send(d,None)
        d["messages"] += result(i)
    assert len(send._pairs) == 2
    assert len([m for m in seen[-1]["messages"] if "reasoning_content" in m]) == 3


@pytest.mark.parametrize("change", [dict(external_limits=False), dict(prefix=[]), dict(model="Qwen"),
                                  dict(read_only=True), dict(effort="low"),dict(context_window=4096)])
def test_host_guard_precedes_any_worker(change):
    args=dict(model=MODEL, prefix=["runner"], effort="high", external_limits=True, transport=None,
              context_window=1048576, qwen_continuity=True)
    with pytest.raises(ValueError,match="isolated evaluation"):
        standalone.session("x", **(args | change))


@pytest.mark.parametrize("enabled", [False, True])
def test_native_session_binding_and_trajectory(monkeypatch, tmp_path, enabled):
    import hashlib
    ref = hashlib.sha256(b"main").hexdigest()
    marker = "fake_backend_marker_208"
    log = tmp_path / "log"
    log.mkdir(mode=0o700)
    delivered = []

    def rpc(self, kind, args):
        assert marker not in json.dumps(args)
        if kind == "head":
            return {"head": "start"}
        if kind == "git_receipt":
            return dict(head="start", status="clean", oid="a"*40, changed=False,
                        ref=ref, branch="main", branches={ref:"a"*40})
        assert kind == "project_read"
        return dict(head="start", output="Total lines: 1\\n1: value")

    def send(payload, timeout):
        delivered.append(marker in json.dumps(payload))
        if len(delivered) == 1:
            return reply(reasoning=marker)
        assert len(delivered) < 8
        return dict(model=MODEL.split(":")[0], choices=[dict(finish_reason="stop",
                    message=dict(role="assistant",content="Reviewed."))])

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    out = standalone.session("Fix calc on a new branch from main and commit your changes.",
                             model=MODEL, effort="high", prefix=["env"], transport=send,
                             external_limits=True, context_window=1048576,
                             trajectory=log/"trace.json", qwen_continuity=enabled)
    assert delivered[:2] == [False, enabled]
    assert marker not in (log/"trace.json").read_text()
    assert marker not in json.dumps(out)
