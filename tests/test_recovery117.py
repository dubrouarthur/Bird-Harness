"""Exercise native recovery through the real repository loop."""
import hashlib
import json

import pytest

from birds import standalone as cli


def call(name, **args):
    return {"type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


@pytest.mark.parametrize("isolated", [False, True])
@pytest.mark.parametrize("reverse", [True, False])
@pytest.mark.parametrize("ignore", ["shell", "two", ""])
def test_mixed_read_shell_has_one_scoped_repair_then_restores_tools(monkeypatch, reverse, ignore, isolated):
    prompts = []
    executed = []
    ref = hashlib.sha256(b"main").hexdigest()

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "base"}
        if kind == "git_receipt":
            return dict(head="base", status="clean", oid="a"*40, changed=False,
                        ref=ref, branch="main", branches={ref:"a"*40})
        executed.append((kind, args.get("path")))
        assert kind == "project_read"
        return dict(head="base", output="Total lines: 1\n1: hello\n")

    def send(payload, timeout):
        tools = {t["function"]["name"] for t in payload.get("tools", [])}
        if isolated:
            assert "project_commit" not in tools
        prompts.append(tools)
        n = len(prompts)
        if n == 1:
            calls = [call("project_read", path="discarded"), call("project_run", command="pwd")]
            if reverse:
                calls.reverse()
        elif n == 2:
            assert tools == {"project_read"} and payload["parallel_tool_calls"] is False
            assert "discarded" not in json.dumps(payload)
            calls = [call("project_read", path="fresh")]
            if ignore == "two":
                calls.append(call("project_read", path="other"))
            if ignore == "shell":
                calls = [call("project_run", command="pwd")]
        elif n == 3:
            assert {"project_run", "project_read", "project_edit"} <= tools
            calls = [call("project_read", path="next")]
        else:
            assert n < 9
            return {"choices": [{"message": {"content": "Review incomplete."}, "finish_reason": "stop"}]}
        return {"choices": [{"message": {"tool_calls": calls}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    out = cli.session("Fix calc on a new branch from main and commit your changes.", model="fixture",
                      effort="high", prefix=[] if isolated else ["env"], transport=send, external_limits=True)
    assert executed == ([("project_read", "next")] if ignore else
                        [("project_read", "fresh"), ("project_read", "next")])
    assert out["outstanding"] and out["work_counters"]["malformed_calls"] == 1 + int(bool(ignore))
