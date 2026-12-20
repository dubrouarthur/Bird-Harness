"""A single Go test can inform the next question but must never certify a suite."""
import copy
import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules
from birds.harness import guard

CMD = "go test -v -run TestAdd ./calc"
GO = "=== RUN   TestAdd\n--- PASS: TestAdd (0.00s)\nPASS\nok\texample.org/calc\t0.002s\n"


def observe(project, command=CMD, output=GO, *, long=True, **extra):
    args = {"command": command, "directory": "src"}
    receipt = {**args, "head": project["head"], "complete": True, "exit": 0, "ok": True, **extra}
    project["last_run"] = receipt
    rules.observe(project, args, receipt, output, long_repository=long)
    return receipt


@pytest.mark.parametrize("cmd, report", [
    (CMD, GO),
    ("go test -v -run=TestAdd", "exit 0\n" + GO.replace("\n", "\r\n")),
    (CMD, "\x1b[32m" + GO.replace("\n", "\r\n") + "\x1b[0m\n[exit code 0]"),
])
def test_one_focused_advisory_without_grant_or_verdict(cmd, report):
    project = {"head": "tip", "made": ["tip"]}
    receipt = observe(project, cmd, report)
    before = copy.deepcopy(project)
    mem = {}
    note = rules.behavior_probe(project, mem)
    assert "public entry point" in note and "wider suite" in note
    assert not rules.behavior_probe(project, mem)
    assert project == before and not rules.current_test(project, "tip")
    assert not rules.replayable(receipt) and not rules.retry(project, "later", subdirectories=True)
    row, = project["check_evidence"].values()
    assert row == {"runner": "go test", "head": "tip", "status": "ok"}
    assert "TestAdd" not in repr(mem) + repr(project["check_evidence"]) + note


@pytest.mark.parametrize("cmd, report", [
    (CMD, GO.replace("0.002s", "(cached)")),
    (CMD, GO.replace("PASS: TestAdd", "PASS: TestOther")),
    (CMD, GO.replace("TestAdd", "TestAdded")),
    (CMD, GO.replace("PASS:", "SKIP:")),
    (CMD, GO.replace("PASS:", "FAIL:")),
    (CMD, GO.replace("example.org/calc", "example.org/mycalc")),
    (CMD, GO + GO), (CMD, GO + "other\n"), (CMD, GO + "\x1b[2J"),
    (CMD, "exit 0\nexit 0\n" + GO), (CMD, guard.redact(GO)),
    (CMD + " | tail -4", GO), (CMD + " 2>&1 | head", GO), (CMD + " || true", GO),
    (CMD + " ./extra", GO), (CMD.replace("TestAdd", "Test.*"), GO),
    ("cd src && " + CMD, GO), ("env DEBUG=1 " + CMD, GO),
])
def test_ambiguous_reports_or_commands_must_not_qualify(cmd, report):
    assert not rules._focused_go_observed(cmd, report)
    project = {"head": "tip", "made": ["tip"]}
    observe(project, cmd, report)
    assert not rules.behavior_probe(project, {})


@pytest.mark.parametrize("changes", [
    {"complete": False}, {"timed_out": True}, {"unverified": True}, {"capture_incomplete": True},
    {"truncated": True}, {"checked_tail": True}, {"clipped": True}, {"omitted": True},
    {"suite_issue": "conflict"}, {"error": "diagnostic"}, {"changed_during_run": True},
    {"background": True}, {"empty_suite": True}, {"ok": False}, {"exit": 1},
    {"exit": False}, {"directory": "wrong"}, {"head": "old"}, {"long": False},
])
def test_even_a_host_marker_cannot_override_a_weak_receipt(changes):
    project = {"head": "tip", "made": ["tip"]}
    observe(project, output=guard.redact(GO), focused_go_observed=True, **changes)
    assert not rules.behavior_probe(project, {})


def test_hint_never_retires_a_display_or_failure():
    project = {"head": "tip", "made": ["tip"]}
    observe(project, CMD + " | tail -4", checked_tail=True)
    observe(project, "go test ./...", "FAIL\n", exit=1, ok=False)
    before = copy.deepcopy(rules.pending(project, "tip"))
    observe(project, output=guard.redact(GO), focused_go_observed=True)
    assert len(before) == 2 and rules.pending(project, "tip") == before
    assert not rules.behavior_probe(project, {})
    assert not rules.current_test(project, "tip")


def test_no_stale_marker_or_reuse_of_an_edited_receipt():
    project = {"head": "tip", "made": ["tip"]}
    observe(project)
    for changes in ({"head": "new"}, {"made": []}, {"made": ["old"]}, {"script_diagnostic": True},
                    {"check_overflow": True}):
        assert not rules.behavior_probe({**project, **changes}, {})
    for flag in ("steer_seen", "steer_pending", "partial", "resuming_empty", "delivered_at_limit",
                 "read_retry_only", "asset_recovery"):
        assert not rules.behavior_probe(project, {flag: True})
    for changes in ({"directory": "other"}, {"command": CMD.replace("TestAdd", "TestSub")}):
        changed = dict(project, last_run={**project["last_run"], **changes})
        assert not rules.behavior_probe(changed, {})
    observe(project, output=guard.redact(GO))
    assert not rules.behavior_probe(project, {})


@pytest.mark.parametrize("matched", [True, False])
def test_actual_session_redacts_both_results_but_only_matching_case_can_prompt(tmp_path, monkeypatch, matched):
    """Real Git, shell, worker and loop. Fixture Go executable and scripted model."""
    for key in list(os.environ):
        if key.startswith("GIT_") or key in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    output = GO if matched else GO.replace("PASS: TestAdd", "PASS: TestOther")
    binary = tmp_path / "go"
    binary.write_text("#!/bin/sh\n[ \"$*\" = 'test -v -run TestAdd ./calc' ] || exit 2\n"
                      "echo ran >> \"$HOME/runs\"\ncat <<'EOF'\n" + output + "EOF\n")
    binary.chmod(0o700)
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)

    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    Path("calc.go").write_text("package calc\nconst N = 1\n")
    git("add", "calc.go")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    script = [
        ("project_run", {"command": "git switch -c revision"}),
        ("project_edit", {"path": "calc.go", "edits": [{"old": "N = 1", "new": "N = 2"}]}),
        ("project_run", {"command": CMD}),
        ("project_commit", {"paths": ["calc.go"], "message": "Adjust calculation"}),
    ]
    turns = []

    def send(payload, timeout):
        turns.append(payload["messages"])
        assert len(turns) <= 14
        if not script:
            return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}
        name, args = script.pop(0)
        call = {"id": "p" + str(len(turns)), "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    report = cli.session("Fix calc on a new branch from main, run go test and commit your changes.",
                         model="fixture", effort="high", prefix=["env"], transport=send, external_limits=True)
    assert not script and (tmp_path / "runs").read_text() == "ran\n"
    tools = "\n".join(m["content"] for m in turns[3] if m["role"] == "tool")
    assert "--- PASS: [REDACTED]" in tools and "PASS: Test" not in tools
    assert sum(m["role"] == "user" and "One focused Go case passed" in m["content"] for m in turns[3]) == int(matched)
    assert "tests remain unverified" in report["outstanding"], report
