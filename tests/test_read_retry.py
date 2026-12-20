"""Retries after ambiguous reads must never execute commands or edits."""
import json

import pytest

from birds import standalone as runner

SECRET = "NEVER_RELAY_REJECTED_ARGUMENTS"


def call(kind, **args):
    return {"function": {"name": kind, "arguments": args}}


BAD = call("project_read", path="fixture", offset=SECRET)
READ = call("project_read", path="fixture")
WRITE = call("project_write", path="other", content=SECRET)
EXEC = call("project_run", command=SECRET)


def run(monkeypatch, replies, *, git=False, cap=32):
    seen, requests = [], []

    def rpc(self, kind, args):
        if kind == "git_receipt":
            return {"head": "r0", "oid": "1" * 40, "branch": "main", "status": "clean", "changed": False}
        if kind == "head":
            return {"head": "r0"}
        seen.append((kind, args))
        return {"head": "r0", "output": "1: fixture", "exit": 0, "timed_out": False}

    def send(payload, timeout):
        assert SECRET not in json.dumps(payload)
        pos = len(requests)
        requests.append(payload)
        assert pos < len(replies) + 3
        if pos >= len(replies):
            return {"choices": [{"message": {"content": "Reviewed."}, "finish_reason": "stop"}]}
        return {"choices": [{"message": {"tool_calls": replies[pos]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(runner.Project, "rpc", rpc)
    out = runner.session("Fix and commit your changes." if git else "Review this file.", model="fixture",
                         transport=send, effort="high", prefix=[], max_steps=cap)
    assert SECRET not in json.dumps(out)
    return seen, requests, out


@pytest.mark.parametrize("git,n", [(False, 2), (True, 2), (True, 3)])
def test_retry_offers_only_a_path_and_resumes_after_explicit_read(monkeypatch, git, n):
    seen, requests, _ = run(monkeypatch, [[BAD]] * n + [[READ]], git=git)
    assert seen == [("project_read", {"path": "fixture"})]
    for request in requests[2:n+1]:
        fn, = [tool["function"] for tool in request["tools"]]
        assert fn["name"] == "project_read"
        assert set(fn["parameters"]["properties"]) == {"path"}
        assert fn["parameters"]["additionalProperties"] is False
    assert len(requests[n + 1]["tools"]) > 1


@pytest.mark.parametrize("attempt", [
    [EXEC], [WRITE], [READ, WRITE], [READ, EXEC], [READ, READ], [BAD],
    [call("project_read", path="fixture", start=1)],
])
def test_mixed_or_nonread_response_is_not_salvaged(monkeypatch, attempt):
    actions, prompts, out = run(monkeypatch, [[BAD], [BAD], attempt])
    assert not actions and len(prompts) == 3 and out["stop"] == "empty_output"


def test_recovery_once_per_task_and_never_for_a_mixed_batch(monkeypatch):
    actions, prompts, out = run(monkeypatch, [[BAD], [BAD], [READ], [BAD], [BAD]])
    assert actions == [("project_read", {"path": "fixture"})] and len(prompts) == 5
    assert out["stop"] == "empty_output"
    actions, prompts, out = run(monkeypatch, [[BAD], [BAD, WRITE]])
    assert not actions and len(prompts) == 2 and out["stop"] == "empty_output"


def test_step_limit_still_applies(monkeypatch):
    actions, _, out = run(monkeypatch, [[BAD], [BAD]], cap=2)
    assert not actions and out["stop"] == "budget"
