"""A failed check can lead to diagnosis, never an implicit retry or a passing receipt."""
from copy import deepcopy
import os
from pathlib import Path
import subprocess

import pytest

from birds import standalone as cli
from birds.canvas import work, work_evidence as rules
from test_contrast115 import RUNS, observe


@pytest.mark.parametrize("cmd,report", RUNS)
def test_nonreplayable_foreground_check_can_prompt_but_cannot_run(cmd, report):
    p = {"head": "current", "made": ["current"]}
    observe(p, cmd, report(3))
    assert rules.current_test(p, "current")
    row = next(iter(p["check_evidence"].values()))
    assert not row.get("command") and not rules.replayable(p["last_run"])
    before = deepcopy(p)
    mem = {}
    assert "public entry point" in rules.behavior_probe(p, mem)
    assert not rules.behavior_probe(p, mem)
    assert p == before
    for changes in ({"directory": "other"}, {"command": cmd + " other"}, {"command": {}},
                    {"directory": ["bad"]}, {"exit": False}, {"checked_tail": True}):
        assert not rules.behavior_probe(dict(p, last_run=dict(p["last_run"], **changes)), {})


def test_go_failure_identity_changes_with_case_not_duration():
    def row(case, elapsed):
        return work.failed_checks(f"    --- FAIL: TestExport/{case} ({elapsed}s)\n" + "x" * 800, "")
    assert row("CaseAlpha", 0.1)
    assert row("CaseAlpha", 0.1) == row("CaseAlpha", 1.71)
    assert row("CaseBeta", 0.1) != row("CaseAlpha", 0.1)


@pytest.mark.parametrize("case", ["changed", "ignored", "wrong_branch", "ordinary", "launcher"])
def test_failed_suite_with_local_changes_gets_one_diagnostic(tmp_path, monkeypatch, case):
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PATH", str(tmp_path) + ":" + os.environ["PATH"])
    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()
    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("value = 1\n")
    git("add", "calc.py")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    fake = tmp_path / "pytest"
    fake.write_text(
        '#!/bin/sh\necho x >> "$HOME/calls"\nn=$(wc -l < "$HOME/calls")\n'
        'if grep -q "value = 3" calc.py; then echo "1 passed in 0.01s"; exit 0; fi\n' +
        ('echo "launcher failed in 0.${n}s"; exit 127\n' if case == "launcher" else
         'echo "FAILED tests/test_value.py::test_value"\necho "1 failed in 0.${n}s"\nexit 1\n'))
    fake.chmod(0o755)
    test = ("project_run", {"command":"pytest -q"})
    actions = [] if case == "wrong_branch" else [("project_run", {"command":"git switch -c revision"})]
    actions += [("project_write", {"path":"calc.py","content":"value = 2\n"}), test, test, test]
    history = []
    def send(payload, timeout):
        history.append(payload)
        assert len(history) < 18
        if not actions and not any("diagnosed" in p for p in history):
            if any(m["role"] == "user" and "Failure review." in m["content"] for m in payload["messages"]):
                payload["diagnosed"] = True
                assert (tmp_path / "calls").read_text().count("x") == 3
                if case == "changed":
                    actions.append(("project_edit", {"path":"calc.py","edits":[{"old":"value = 2","new":"value = 3"}]}))
                actions.append(test)
        if not actions:
            return dict(choices=[dict(message=dict(content="Review."), finish_reason="stop")])
        name, args = actions.pop(0)
        call = dict(type="function", id=f"op{len(history)}", function=dict(name=name, arguments=args))
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])
    result = cli.session("Fix calc on a new branch from main and commit your changes.", model="fixture",
                         effort="high", transport=send, external_limits=case!="ordinary", prefix=["env"])
    eligible = case in ("changed", "ignored")
    assert sum("diagnosed" in p for p in history) == int(eligible)
    assert (tmp_path / "calls").read_text().count("x") == 3 + int(eligible)
    assert git("rev-parse", "HEAD") == base and result["outstanding"]
    if case == "changed":
        assert Path("calc.py").read_text() == "value = 3\n"
        assert result["stop"] != "stuck"
    else:
        assert result["stop"] == "stuck"
        assert result["work_counters"]["stop_command_failure"] == 1

@pytest.mark.parametrize("change", [
    {"timed_out": True}, {"unverified": True}, {"background": True}, {"capture_incomplete": True},
    {"changed_during_run": True}, {"checked_tail": True}, {"exit": True}, {"exit": 127}, {"head": "previous"},
    {"directory": "other"}, {"command": "pytest -q other"}, {"failed_checks": ""}, {"complete": False}
])
def test_failure_diagnostic_requires_same_final_receipt(change):
    args = {"command":"pytest -q"}
    last = dict(command=args["command"], head="h", exit=1, complete=True, ok=False, failed_checks="case")
    project = dict(head="h", made=["h"], last_run=last)
    rules.observe(project, args, last, "FAILED test_a.py::test_case\n1 failed in 0.1s", long_repository=True)
    assert rules.diagnostic_failure(project, args)
    last.update(change)
    assert not rules.diagnostic_failure(project, args)
