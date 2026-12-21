"""Simulated tool calls with temporary Git and real unittest workers. No inference."""

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work

NOTE = "Check #1 failed twice before this save."
CHECK = "python3 -m unittest -q test_counter"


@pytest.mark.parametrize(
    "scenario", ["ignored", "resolved", "native_edit", "different_failure", "late_fix", "direct", "ignored_again"]
)
def test_repeat_after_write(tmp_path, monkeypatch, scenario):
    root = tmp_path / "demo"
    root.mkdir()
    monkeypatch.chdir(root)
    env = {
        "HOME": str(tmp_path),
        "LANG": "C.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PATH": f"{Path(sys.executable).parent}:{os.defpath}",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
    }

    def git(*args):
        return subprocess.check_output(
            ["git", *args], env=env, text=True, timeout=8
        ).strip()

    git("init", "-q", "-b", "main")
    Path("counter.py").write_text("value = 1\n")
    Path("test_counter.py").write_text(
        "import unittest, counter\nclass Test(unittest.TestCase):\n"
        " def test_value(self): self.assertGreater(counter.value, 0)\n"
    )
    Path("test_limit.py").write_text(
        "import unittest, counter\nclass Test(unittest.TestCase):\n"
        " def test_limit(self): self.assertTrue(counter.value < 10)\n"
    )
    git("add", "--", ".")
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

    def run(cmd):
        return "project_run", {"command": cmd}

    bad = "python3 -m unittest -q test_limit"

    def save(n):
        return "project_write", {"path": "counter.py", "content": f"value = {n}\n"}

    edit = (
        "project_edit",
        {"path": "counter.py", "edits": [{"old": "value = 12", "new": "value = 13"}]},
    )
    plan = [
        run("git switch -c demo"),
        save(11),
        run(bad),
        save(12),
        run(bad),
        edit if scenario == "native_edit" else save(13),
        run(
            "python3 -m unittest -q test_absent"
            if scenario == "different_failure"
            else CHECK
        ),
        run(bad),
    ]
    # These two sequences are fixed before the first response. The repair
    # must be reachable without interpreting a version-specific reminder.
    correction = [
        save(9),
        run(bad),
        run(CHECK),
        run("git diff --stat"),
        ("project_commit", {"paths": ["counter.py"], "message": "Set the requested value"}),
    ]
    if scenario == "direct":
        del plan[-2]
    if scenario in {"late_fix", "direct"}:
        plan.extend(correction)
    if scenario == "ignored_again":
        plan.extend([save(14), run(bad)])
    turns, executions = [], []
    original = cli.Project.rpc

    def execute(self, name, args):
        outcome = original(self, name, args)
        if name == "project_run":
            executions.append(args["command"])
        elif name == "project_commit":
            executions.append(name)
        return outcome

    monkeypatch.setattr(cli.Project, "rpc", execute)

    def send(payload, timeout):
        messages = payload["messages"]
        turns.append(
            "\n".join(
                r.get("content", "") for r in messages[-2:] if r["role"] != "assistant"
            )
        )
        assert len(turns) <= 35
        if scenario == "resolved" and NOTE in turns[-1]:
            plan[:] = correction
        current = plan.pop(0) if plan and payload.get("tools") else None
        if current is None:
            return {
                "choices": [
                    {
                        "message": {"content": "Review requested."},
                        "finish_reason": "stop",
                    }
                ]
            }
        name, args = current
        call = {
            "id": f"p{len(turns)}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    result = cli.session(
        "Set the counter to 9 on a new branch from main, run test_counter and commit your changes.",
        model="fixture",
        effort="high",
        transport=send,
        prefix=["env", "-i", *(f"{k}={v}" for k, v in env.items())],
        external_limits=True,
        context_window=1048576,
        max_output_tokens=393216,
    )
    counts = result["work_counters"]
    assert git("rev-parse", "main") == base
    assert counts["runs_refused"] == 0
    recovery = scenario in {"late_fix", "direct", "ignored", "ignored_again"}
    assert executions.count(bad) == 3 + (scenario in {"late_fix", "direct", "ignored_again"})
    assert counts.get("revised_check_recovery", 0) == int(recovery)
    assert sum("failed on the revised file" in turn for turn in turns) == int(recovery)
    assert not any(NOTE in t for t in turns[:7])
    if scenario in ("ignored", "resolved", "late_fix", "ignored_again"):
        assert [i + 1 for i, t in enumerate(turns) if NOTE in t] == [8]
        assert counts["repeat_risk_notice"] == 1
    else:
        assert all(NOTE not in t for t in turns)
        assert not counts.get("repeat_risk_notice")
    if scenario in ("resolved", "late_fix", "direct"):
        assert counts["failed_here"] == counts["open_checks"] == 0
        assert git("rev-parse", "HEAD") != base and git("status", "--short") == ""
        assert executions.count("project_commit") == 1
        assert Path("counter.py").read_text() == "value = 9\n"
    else:
        assert (
            git("rev-parse", "HEAD") == base
            and git("status", "--short") == "M counter.py"
        )
        assert counts["failed_here"] >= 1 and "project_commit" not in executions
        if scenario == "ignored":
            assert result["stop"] != "stuck" and len(turns) <= 13
        elif scenario == "native_edit":
            assert counts["retry_after_edit"] == 1 and result["stop"] != "stuck"
        else:
            assert counts["gates"] == 0 and counts["stop_command_failure"] == 1
            assert result["stop"] == "stuck" and len(turns) == (11 if scenario == "ignored_again" else 9)


def state():
    failure = {
        "check_number": 2,
        "head": "old",
        "status": "failed",
        "assertion_failed": True,
    }

    key = hashlib.sha256(json.dumps(["", CHECK]).encode()).hexdigest()[:32]
    checks = {
        "failed": failure,
        key: {"head": "now", "status": "ok", "confirmed_summary": True},
    }
    p = {
        "head": "now",
        "made": ["old", "now"],
        "check_evidence": checks,
        "last_run": {
            "head": "now",
            "command": CHECK,
            "ok": True,
            "exit": 0,
            "complete": True,
        },
    }
    return p, {"files": {"sensitive.py": "write"}}, failure


@pytest.mark.parametrize("reply", [True, False, None, 1, "after_commit"])
@pytest.mark.parametrize("lang", ["fr", "en"])
def test_only_positive_git_receipt(reply, lang):
    p, m, failure = state()
    old = copy.deepcopy((p, m))
    calls = []
    note = work._repeat_risk_note(
        p, m, failure, lambda h, paths: calls.append((h, paths)) or reply, lang
    )
    assert ("n°2" if lang == "fr" else "#2") in note if reply is True else not note
    assert "sensitive" not in note and "git add" not in note
    assert calls == [("now", ("sensitive.py",))] and (p, m) == old


@pytest.mark.parametrize(
    "issue",
    [
        "replaced",
        "retired",
        "unconfirmed",
        "imported",
        "weak",
        "different",
        "current",
        "other_failure",
        "steer_pending",
        "steer_seen",
        "cuts",
        "background",
        "gates",
        "partial",
        "timed_out",
        "check_overflow",
        "no_commit",
        "changed_during_run",
        "script_diagnostic",
        "checked_tail",
        "capture_incomplete",
        "save_uncertain",
        "external_revision_seen",
    ],
)
def test_inconclusive_or_superseded_evidence_skips_git(issue):
    p, m, failure = state()
    checks = p["check_evidence"]
    if issue == "replaced":
        checks["failed"] = dict(failure)
    elif issue == "retired":
        checks.pop("failed")
    elif issue == "unconfirmed":
        list(checks.values())[1].pop("confirmed_summary")
    elif issue == "imported":
        p = copy.deepcopy(p)
    elif issue == "weak":
        failure.pop("assertion_failed")
    elif issue == "different":
        p["last_run"]["command"] = "echo not-a-test"
    elif issue == "current":
        failure["head"] = "now"
    elif issue == "other_failure":
        checks["other"] = {"status": "failed", "head": "now"}
    elif issue == "no_commit":
        m["files"].clear()
    else:
        p[issue] = m[issue] = p["last_run"][issue] = True
    assert not work._repeat_risk_note(
        p, m, failure, lambda *_: pytest.fail("unexpected inspection"), "en"
    )


@pytest.mark.parametrize("batch", [False, True])
def test_other_stops_are_not_command_failures(tmp_path, monkeypatch, batch):
    from test_read_batch_stop import exercise, read

    batches = [
        [read(k) for k in "abc"],
        [read(k) for k in (["d", "e", "../outside"] if batch else "de")],
    ]
    _, requests, result = exercise(tmp_path, monkeypatch, batches)
    counters = result["work_counters"]
    assert result["stop"] == "stuck" and not requests[-1].get("tools")
    assert {k for k in counters if k.startswith("stop_")} == {
        "stop_read_batch_failure" if batch else "stop_tool_failure"
    }
