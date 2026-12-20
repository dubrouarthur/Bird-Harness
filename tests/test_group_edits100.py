"""Two or three independent edits can share a single original file revision."""
import copy
import json
from pathlib import Path
import subprocess

import pytest

from birds import standalone as cli
from birds.canvas import exactedit
from birds.harness import guard


def edit(index, old, new, path="calc.py"):
    return {"id": f"edit{index}", "type": "function",
            "function": {"name": "project_edit", "arguments": {
                "path": path, "edits": [{"old": old, "new": new}]}}}


def decode(calls, reason="tool_calls", **opts):
    packet = {"choices": [{"message": {"tool_calls": calls}, "finish_reason": reason}]}
    return cli.decode_response(packet, diagnostics=True,
                               **dict({"repo_tools": True, "commit_tool": True, "native": True}, **opts))[2]


def pair():
    return [edit(0, "x = 0", "x = 8"), edit(1, "y = 0", "y = 9")]


@pytest.mark.parametrize("kind", [
    "shell", "read", "write", "commit", "two_paths", "alias", "duplicate_id", "bad_second",
    "dependency", "same_target", "line", "replace_all", "truncated", "native_off",
    "no_commit", "read_only", "too_many", "invalid_utf8", "traversal", "absolute",
])
def test_reject_unsafe_merges(kind):
    calls, opts = pair(), {}
    second = calls[1]["function"]
    args = second["arguments"]
    change = args["edits"][0]
    if kind in {"shell","read","write","commit"}:
        second.update({
            "shell":dict(name="project_run", arguments={"command":"git status"}),
            "read":dict(name="project_read", arguments={"path":"calc.py"}),
            "write":dict(name="project_write", arguments={"path":"calc.py","content":"new"}),
            "commit":dict(name="project_commit", arguments={"paths":["calc.py"],"message":"Title"}),
        }[kind])
    elif kind == "two_paths":
        args["path"] = "other.py"
    elif kind == "alias":
        args["path"] = "./calc.py"
    elif kind == "duplicate_id":
        calls[1]["id"] = calls[0]["id"]
    elif kind == "bad_second":
        del change["old"]
    elif kind == "dependency":
        change["old"] = "x = 8"
    elif kind == "same_target":
        change["old"] = "x = 0"
    elif kind == "line":
        change["line"] = 2
    elif kind == "replace_all":
        change["replace_all"] = True
    elif kind == "truncated":
        opts["reason"] = "length"
    elif kind == "native_off":
        opts["native"] = False
    elif kind == "no_commit":
        opts["commit_tool"] = False
    elif kind == "read_only":
        opts["read_only"] = True
    elif kind == "too_many":
        args["edits"] = [{"old": f"prior_{i}", "new": f"next_{i}"} for i in range(exactedit.MAX_EDITS)]
    elif kind == "invalid_utf8":
        change["new"] = "\ud800"
    elif kind in {"traversal", "absolute"}:
        for c in calls:
            c["function"]["arguments"]["path"] = "../calc.py" if kind=="traversal" else "/tmp/calc.py"
    out = decode(calls, **opts)
    assert "validated_calls" not in out
    assert out.get("cut_call") or out.get("incomplete_tool_batch")


@pytest.mark.parametrize("case", ["ok", "triple", "crlf", "overlap", "absent", "competing", "ambiguous"])
def test_one_snapshot_and_one_save(tmp_path, monkeypatch, case):
    monkeypatch.chdir(tmp_path)
    path = Path("calc.py")
    raw = b"x = 0\ny = 0\nz = 0\n"
    if case == "crlf":
        raw = raw.replace(b"\n", b"\r\n")
    if case == "ambiguous":
        raw += b"x = 0\n"
    path.write_bytes(raw)
    calls = pair()
    if case == "triple":
        calls.append(edit(2, "z = 0", "z = 7"))
    if case == "overlap":
        calls[1] = edit(1, " = 0\ny = 0", " = 10")
    if case == "absent":
        calls[1] = edit(1,"does_not_exist","stop")
    original = copy.deepcopy(calls)
    proposal, = decode(calls)["validated_calls"].calls
    assert calls == original
    assert proposal["name"] == "project_edit"
    assert len(proposal["arguments"]["edits"]) == len(calls)
    p = cli.Project([], [])
    events = []
    real = p.rpc

    def rpc(name, args):
        events.append(name)
        if case == "competing" and name == "project_write":
            path.write_bytes(b"external\n")
        return real(name, args)

    p.rpc = rpc
    if case in {"ok","crlf","triple"}:
        p.execute("project_edit", proposal["arguments"])
        expected = raw.replace(b"x = 0", b"x = 8").replace(b"y = 0", b"y = 9")
        assert path.read_bytes() == (expected.replace(b"z = 0",b"z = 7") if case == "triple" else expected)
        assert events == ["project_read","project_write"] and len(p.state["made"]) == 1
    else:
        with pytest.raises(guard.ToolError):
            p.execute("project_edit", proposal["arguments"])
        assert path.read_bytes() == (b"external\n" if case == "competing" else raw)
        assert not p.state["made"]
        assert events.count("project_write") == int(case == "competing")


def test_transport_one_receipt(tmp_path,monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    monkeypatch.chdir(root)
    path = Path("calc.py")
    path.write_text("x = 0\ny = 0\n")
    for args in (["init","-b","main"], ["add","calc.py"],
                 ["-c","user.name=Test","-c","user.email=test@example.invalid","commit","-m","base"]):
        subprocess.run(["git",*args],check=True)
    trace = tmp_path/"trace.json"
    batches = [[{"id":"switch","function":{"name":"project_run","arguments":{"command":"git switch -c update"}}}],
               pair()]
    def send(payload,timeout):
        if batches:
            return dict(choices=[dict(message=dict(tool_calls=batches.pop(0)),finish_reason="tool_calls")])
        messages = payload["messages"]
        edit_messages = [m for m in messages if any(c["function"]["name"] == "project_edit"
                         for c in m.get("tool_calls",[]))]
        assert len(edit_messages) == 1 and len(edit_messages[0]["tool_calls"]) == 1
        return dict(choices=[dict(message=dict(content="Review."),finish_reason="stop")])

    result = cli.session("Change both values on a new branch from main and commit your changes.",
                         model="fixture", effort="high", prefix=["env"], transport=send,
                         external_limits=True, trajectory=trace)
    actions = [c for step in json.loads(trace.read_text())["steps"] for c in step.get("tool_calls",[])]
    edits = [c for c in actions if c["function_name"]=="project_edit"]
    assert len(edits)==1 and len(edits[0]["arguments"]["edits"])==2
    assert result["outstanding"] and result["work_counters"]["writes"]==1
    assert path.read_text()=="x = 8\ny = 9\n"
    assert subprocess.check_output(["git","rev-list","--count","HEAD"]).strip() == b"1"
