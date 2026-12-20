"""Filtered results are not success. An exact, independent direct check can resolve an unknown display."""

import json
import os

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
    rules.observe(project, args, receipt, report)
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
    rules.observe(project.state, args, r, text)
    assert len(pending(project.state)) == 1 and not rules.replayable(r)
    assert pending(project.state)[0]["status"] == "failed"
