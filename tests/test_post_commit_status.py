"""A fresh status receipt can explain a refused shell check. It never grants a shell call."""

import pytest

from birds import standalone
from birds.harness import guard

_TEST = "pytest -q"
_COMMIT = "git commit -m repair -- fixture.py"
PROOF = "An independent Git check confirms a new local commit"
BASE = ["r1", *(f"echo inspect-{k}" for k in range(8)), _TEST, "git diff --stat", "git add -- fixture.py", _COMMIT]


def simulate(monkeypatch, additional, case="normal"):
    script = [*BASE, *additional]
    state = {"head": "r0"}
    sent, used = [], []
    def rpc(self, op, args):
        if op == "head":
            return {"head": state["head"]}
        if op == "git_receipt":
            done = state.get("committed")
            if done and case == "missing":
                raise guard.ToolError("Unavailable")
            return {
                "head": "different" if done and case == "head" else state["head"],
                "status": ("dirty" if done and case == "dirty" else "unknown" if done and case == "unknown"
                           else "clean" if done or state["head"] == "r0" else "dirty"),
                "oid": "bad" if done and case == "oid" else ("1" if not done or case == "origin" else "2") * 40,
                "changed": bool(done and case != "unchanged"),
                "branch": "" if done and case == "detached" else "main",
            }
        if op == "project_write":
            state["head"] = "r1"
            return {"head": "r1", "output": "Saved."}
        assert op == "project_run"
        cmd = args["command"]
        used.append(cmd)
        if cmd == _COMMIT:
            state["committed"] = True
            if case == "commit_changed_files":
                state["head"] = "r2"
            return {"head": state["head"], "exit": int(case == "failed"), "timed_out": case == "timeout",
                    "capture_incomplete": case == "incomplete", "output": "Commit attempted."}
        return {"head": state["head"], "exit": 0, "timed_out": False,
                "output": "1 passed in 0.02s" if cmd == _TEST else cmd}

    def send(payload, timeout):
        i = len(sent)
        sent.append(payload["messages"])
        assert i < len(BASE) + 6
        if i >= len(script):
            return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}
        if i == 0:
            tool, args = "project_write", {"path": "fixture.py", "content": "r1"}
        else:
            tool = "project_run"
            args = {"command": script[i]}
            if i == len(BASE):
                if case == "cwd":
                    args["directory"] = "sub"
                elif case == "extra_args":
                    args["timeout_s"] = 20
        action = {"id": f"call{i}", "type": "function", "function": {"name": tool, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [action]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session("Fix it and commit your changes.", transport=send, model="fixture",
                       effort="high", prefix=[], max_steps=40, external_limits=True)
    return result, used, [m["content"] for m in sent[-1] if m["role"] == "tool"]


@pytest.mark.parametrize("command", ["git status", "git status --short", "git status -s"])
def test_one_fresh_non_shell_status(monkeypatch, command):
    result, commands, messages = simulate(monkeypatch, [command, "git status --short"])
    assert commands[-1] == _COMMIT and commands.count(_COMMIT) == 1
    assert command not in commands and "git status --short" not in commands
    assert sum(PROOF in m for m in messages) == 1
    assert "Command not run" in messages[-2] and PROOF in messages[-2]
    assert "Do not repeat" in messages[-1] and PROOF not in messages[-1]
    assert not any("Review with git status" in m for m in messages[-2:])
    assert not result["outstanding"]


@pytest.mark.parametrize("command", [
    "git status && git push", "git status; git commit", "git status -s\nls", "git status --short -- .",
    "git status >/tmp/status.txt", "git status -sb", "git status --porcelain=v2",
    "git diff --stat", "git push", "git commit -m other -- fixture.py", "env git status",
])
def test_no_other_action_means_status(monkeypatch, command):
    _, commands, messages = simulate(monkeypatch, [command])
    assert command not in commands[commands.index(_COMMIT)+1:]
    assert PROOF not in messages[-1] and "Do not repeat" in messages[-1]


@pytest.mark.parametrize("case", [
    "dirty", "missing", "head", "oid", "unchanged", "origin", "detached", "unknown", "timeout",
    "failed", "incomplete", "commit_changed_files", "extra_args", "cwd",
])
def test_only_the_original_commit_followed_by_a_matching_live_receipt(monkeypatch, case):
    _, used, messages = simulate(monkeypatch, ["git status --short"], case)
    assert _COMMIT in used and "git status --short" not in used
    assert not any(PROOF in message for message in messages)
