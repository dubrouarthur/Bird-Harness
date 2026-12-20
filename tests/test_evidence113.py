"""Filtered results are not success. Corrections must survive one real Git cycle."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules

DIRECT = "pytest -q tests/test_math.py"
OK = "exit 0\n..               [100%]\n2 passed in 0.02s\n"


def observe(project, cmd, report=OK, directory="", **change):
    args = {"command": cmd, "directory": directory}
    receipt = {
        **args,
        "head": project["head"],
        "complete": True,
        "exit": 0,
        "ok": True,
        **change,
    }
    project["last_run"] = receipt
    rules.observe(project, args, receipt, report, long_repository=True)
    return receipt


def pending(p):
    return rules.pending(p, p["head"])


@pytest.mark.parametrize("view", [" | tail", " 2>&1|tail -1", " | tail -n 8"])
def test_direct_exact_pass_closes_only_its_display(view):
    p = {"head": "r"}
    first = observe(p, DIRECT + view, checked_tail=True)
    assert not rules.current_test(p, "r") and len(pending(p)) == 1
    assert not rules.replayable(first) and "test_math" not in json.dumps(
        p["check_evidence"]
    )
    observe(p, DIRECT)
    assert not pending(p) and rules.current_test(p, "r")
    observe(p, DIRECT + view, checked_tail=True)
    assert not rules.current_test(p, "r") and len(pending(p)) == 1


@pytest.mark.parametrize(
    "report",
    [
        "",
        "2 passed in 0.02s\n",
        OK.replace("2 passed", "3 passed"),
        "FAIL\n" + OK,
        OK + "extra\n",
    ],
)
def test_untrusted_summary(report):
    p = {"head": "r"}
    observe(p, DIRECT + " | tail", checked_tail=True)
    observe(p, DIRECT, report)
    assert pending(p) and not rules.current_test(p, "r")


@pytest.mark.parametrize(
    "change",
    [
        {"directory": "other"},
        {"timed_out": True},
        {"capture_incomplete": True},
        {"exit": 1, "ok": False},
        {"exit": True},
        {"truncated": True},
        {"changed_during_run": True},
        {"clipped": True},
        {"unverified": True},
        {"error": "error"},
        {"head": "old"},
        {"complete": False},
    ],
)
def test_inconclusive_does_not_discharge(change):
    p = {"head": "r"}
    observe(p, DIRECT + " | tail", checked_tail=True)
    observe(p, DIRECT, **change)
    assert pending(p) and not rules.current_test(p, "r")


@pytest.mark.parametrize(
    "case",
    ["failed", "old", "different", "unsafe", "missing", "mutated", "chained", "other"],
)
def test_preserve_other_evidence(case):
    p = {"head": "r"}
    view = DIRECT + " | tail"
    if case == "chained":
        view += " | cat"
    if case == "unsafe":
        view += " || true"
    observe(
        p,
        view,
        checked_tail=case != "missing",
        changed_during_run=case == "mutated",
        exit=1 if case == "failed" else 0,
        ok=case != "failed",
    )
    if case == "old":
        p["head"] = "r2"
    if case == "other":
        observe(p, "pytest -q other.py", exit=1, ok=False)
    observe(p, DIRECT if case != "different" else DIRECT + " -x")
    assert pending(p) and not rules.current_test(p, p["head"])


@pytest.mark.parametrize(
    "tool",
    [
        "pnpm test",
        "npm test",
        "npx jest",
        "pnpm exec vitest run",
        "yarn test:unit",
        "cargo test",
        "go test ./...",
        "pytest -q",
    ],
)
def test_real_exit_survives_tail(tool, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for k in ("ENV", "BASH_ENV", "BASHOPTS", "SHELLOPTS"):
        monkeypatch.delenv(k, raising=False)
    binary = tmp_path / tool.split()[0]
    binary.write_text("#!/bin/sh\nprintf 'first diagnostic\\nlast line\\n'\nexit 9\n")
    binary.chmod(0o700)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    project = cli.Project([], [])
    args = {"command": tool + " 2>&1 | tail -1"}
    text = project.execute("project_run", args)
    r = project.state["last_run"]
    assert r.get("checked_tail") and r["exit"] == 9 and not r["ok"]
    assert "Pipeline failed" in text
    rules.observe(project.state, args, r, text, long_repository=True)
    assert len(pending(project.state)) == 1 and not rules.replayable(r)
    assert pending(project.state)[0]["status"] == "failed"


def test_notice_after_confirmed_local_commit_only_once(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))

    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("n=1\n")
    git("add", "calc.py")
    git(
        "-c",
        "user.name=Local",
        "-c",
        "user.email=t@example.invalid",
        "commit",
        "-qm",
        "base",
    )
    base = git("rev-parse", "HEAD")
    script = [
        ("project_run", {"command": "git switch -c revision"}),
        ("project_edit", {"path": "calc.py", "edits": [{"old": "n=1", "new": "n=2"}]}),
        ("project_run", {"command": "git diff --stat"}),
        ("project_commit", {"paths": ["calc.py"], "message": "Edit value"}),
        ("project_edit", {"path": "calc.py", "edits": [{"old": "n=2", "new": "n=3"}]}),
        ("project_edit", {"path": "calc.py", "edits": [{"old": "n=3", "new": "n=4"}]}),
    ]
    outputs = []

    def send(payload, timeout):
        outputs.append(
            [m["content"] for m in payload["messages"] if m["role"] == "tool"]
        )
        assert len(outputs) < 12
        if not script:
            return {
                "choices": [
                    {"message": {"content": "Review."}, "finish_reason": "stop"}
                ]
            }
        name, args = script.pop(0)
        call = {
            "id": "x" + str(len(outputs)),
            "type": "function",
            "function": {"name": name, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    cli.session(
        "Fix calc on a new branch from main and commit your changes.",
        model="fixture",
        effort="high",
        prefix=["env"],
        transport=send,
        external_limits=True,
    )
    assert not script
    assert git("rev-parse", "main") == base and git("show", "HEAD:calc.py") == "n=2"
    assert git("rev-list", "--count", base + "..HEAD") == "1"
    assert (
        git("status", "--porcelain") == "M calc.py"
        and Path("calc.py").read_text() == "n=4\n"
    )
    marker = "New edits are outside the earlier local commit"
    assert not any(marker in m for m in outputs[4])
    assert marker in outputs[5][-1] and sum(marker in m for m in outputs[6]) == 1
