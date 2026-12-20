"""Conservative one-shot notices for a command that cannot verify its own output."""

from copy import deepcopy

import pytest

from birds.canvas import work_evidence as rules


def evidence(command, **changes):
    return {
        "command": command,
        "ok": True,
        "exit": 0,
        "head": "a",
        "complete": True,
        **changes,
    }


@pytest.mark.parametrize(
    "command",
    [
        "go test ./... | grep PASS",
        "go test ./sub -run TestFoo 2>&1 | head -40",
        "cd /work && go test -run 'Test(A|B)' ./pkg | tail -10 | grep PASS",
        "cd src && go test -v ./... | rg FAIL",
    ],
)
def test_filter_notice(command):
    receipt = evidence(command)
    prior = deepcopy(receipt)
    mem = {}
    hint = rules.go_observation_notice(receipt, mem, "en")
    assert "filter" in hint and "exit" in hint and "same" in hint
    assert "TestFoo" not in hint and command not in hint
    assert not rules.go_observation_notice(receipt, mem, "en")
    assert receipt == prior and all(type(v) is int for v in mem.values())


def test_coverage_notice():
    receipt = evidence(
        "go test -count=1 -coverprofile=results.xml ./...", changed_during_run=True
    )
    mem = {}
    assert "rapport" in rules.go_observation_notice(receipt, mem, "fr")
    assert not rules.go_observation_notice(receipt, mem, "fr")
    assert receipt["changed_during_run"]
    assert "scratch" in rules.go_observation_notice(receipt, {}, "en")


@pytest.mark.parametrize(
    "command",
    [
        "echo go test | head",
        "go test -v ./...",
        "go test -coverprofile=ignored",
        "go test -run 'Test(A|B)'",
        "go test && echo foo | grep ok",
        "cd ../ && go test | head",
        "go test -v | tail -10",
        "go test -v | head -1; echo x",
        "go test -v | grep x\necho ok",
        "pytest | grep ok",
        "go test | $(echo head)",
    ],
)
def test_no_guess(command):
    assert not rules.go_observation_notice(evidence(command), {}, "en")


@pytest.mark.parametrize(
    "changes",
    [
        {"unverified": True},
        {"error": "error"},
        {"timed_out": True},
        {"capture_incomplete": True},
        {"exit": False},
        {"ok": False},
        {"background": True},
        {"checked_tail": True},
        {"exit": 1},
        {"complete": False},
        {"changed_during_run": True},
        {"suite_issue": "conflict"},
    ],
)
def test_no_positive_assumption(changes):
    assert not rules.go_observation_notice(
        evidence("go test ./... | grep ok", **changes), {}, "en"
    )


@pytest.mark.parametrize(
    "command, marker",
    [
        ("go test ./... | grep PASS", "filter can hide"),
        ("go test -coverprofile=results.xml ./...", "coverage report may contribute"),
    ],
)
def test_command_notice_delivered_once_without_changing_status(
    monkeypatch, command, marker
):
    from birds import standalone as cli

    seen = []
    calls = []
    branches = cli._named_base(
        "Fix demo on a new branch from main, run go test and commit your changes."
    )

    def rpc(self, kind, args):
        head = str(len(calls)) if "coverprofile" in command else "initial"
        if kind == "head":
            return {"head": head}
        if kind == "git_receipt":
            return {
                "status": "clean",
                "oid": "a" * 40,
                "branches": {branches: "a" * 40},
                "ref": branches,
                "branch": "main",
                "changed": False,
                "head": head,
            }
        assert kind == "project_run"
        calls.append(args["command"])
        return {
            "head": "changed" if "coverprofile" in command else head,
            "output": "PASS\n",
            "exit": 0,
            "timed_out": False,
        }

    def send(payload, timeout):
        seen.append(
            [m.get("content") or "" for m in payload["messages"] if m["role"] == "tool"]
        )
        assert len(seen) < 10
        if len(seen) <= 2:
            proposal = {
                "type": "function",
                "function": {"name": "project_run", "arguments": {"command": command}},
            }
            return {
                "choices": [
                    {
                        "message": {"tool_calls": [proposal]},
                        "finish_reason": "tool_calls",
                    }
                ]
            }
        return {
            "choices": [
                {"message": {"content": "Checks attempted."}, "finish_reason": "stop"}
            ]
        }

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    out = cli.session(
        "Fix demo on a new branch from main, run go test and commit your changes.",
        model="fixture",
        effort="high",
        prefix=["env"],
        transport=send,
        external_limits=True,
    )
    assert seen[1] and marker in seen[1][-1]
    assert sum(marker in m for m in seen[2]) == 1
    assert calls == [command, command]
    assert out["outstanding"]
