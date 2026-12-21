"""Simulated tool calls with temporary Git and real unittest workers. No inference."""

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work

NOTE = "Two identical Git inspections."
STATUS = "git status --short"
CHECK = "python3 -m unittest -q test_counter"


@pytest.mark.parametrize(
    "scenario", ["ignored", "respond", "failed", "current", "different", "staged"]
)
def test_cli_late_edit(tmp_path, monkeypatch, scenario):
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
        " def test_limit(self): self.assertLess(counter.value, 10)\n"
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

    def edit(old, new):
        return "project_edit", {
            "path": "counter.py",
            "edits": [{"old": old, "new": new}],
        }

    probe = "git diff --stat" if scenario == "respond" else STATUS
    plan = [
        run("git switch -c demo"),
        edit("value = 1", "value = 2"),
        run(CHECK),
        edit("value = 2", "value = 30"),
    ]
    if scenario == "failed":
        plan.append(run("python3 -m unittest -q test_limit"))
    elif scenario == "current":
        plan.append(run(CHECK))
    elif scenario == "staged":
        plan.append(run("git add -- counter.py"))
    plan += [run(probe), run("git diff --stat" if scenario == "different" else probe)]
    turns, executions = [], []
    original = cli.Project.rpc

    def execute(self, name, args):
        outcome = original(self, name, args)
        if name == "project_run":
            executions.append(args["command"])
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
        # A scripted response to the early signal. The model still requests both operations.
        if scenario == "respond" and len(turns) == 7 and NOTE in turns[-1]:
            plan.extend(
                [
                    run(CHECK),
                    (
                        "project_commit",
                        {"paths": ["counter.py"], "message": "Adjust value"},
                    ),
                ]
            )
        if not plan and scenario != "ignored":
            return {
                "choices": [{"message": {"content": "End."}, "finish_reason": "stop"}]
            }
        name, args = plan.pop(0) if plan else run(probe)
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
        "Set the counter to 30 on a new branch from main, run test_counter and commit your changes.",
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
    assert Path("counter.py").read_text() == "value = 30\n"
    assert counts["writes"] == 2
    if scenario in ("ignored", "respond"):
        assert [i + 1 for i, t in enumerate(turns) if NOTE in t] == [7]
        assert "earlier revisions" in turns[6]
        assert executions.count(probe) == 2
        if scenario == "ignored":
            assert "Not run again" in turns[7] and all(
                "edit a file" not in t for t in turns
            )
            assert (
                counts["runs"] == 4
                and counts["refused_repeat"] == counts["runs_refused"] == 11
            )
            assert (
                counts["stale_checks"]
                == counts["open_checks"]
                == counts["stop_idle"]
                == 1
            )
            assert git("rev-parse", "HEAD") == base
        else:
            assert executions.count(CHECK) == 2 and not counts["open_checks"]
            assert git("rev-parse", "HEAD") != base and not git("status", "--short")
    else:
        assert all(NOTE not in t for t in turns)
        if scenario == "failed":
            assert counts["failed_here"] == 1


def sample():
    project = {
        "head": "new",
        "made": ["old", "new"],
        "check_evidence": {
            "a": {"head": "old", "status": "ok", "confirmed_summary": True}
        },
    }
    mem = {"files": {"internal.py": "edit"}}
    return project, mem


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_advice_is_read_only(lang):
    project, mem = sample()
    before = copy.deepcopy((project, mem))
    calls = []

    def inspect(head, paths):
        calls.append((head, paths))
        return True

    note = work._stale_review_note(project, mem, inspect, lang)
    assert ("version antérieure" if lang == "fr" else "earlier revisions") in note
    assert "internal" not in note and "git add" not in note
    assert (project, mem) == before and calls == [("new", ("internal.py",))]


@pytest.mark.parametrize("receipt", [0, 1, "yes", {}, None, False])
def test_host_requirements(receipt):
    project, mem = sample()
    assert not work._stale_review_note(project, mem, lambda *_: receipt, "en")


@pytest.mark.parametrize(
    "field",
    [
        "partial",
        "resuming_empty",
        "steer_seen",
        "steer_pending",
        "asset_recovery",
        "read_retry_only",
        "gates",
        "reserved_suite",
        "delivery_review",
        "finish_review",
        "delivered_at_limit",
        "save_error",
        "save_uncertain",
        "external_revision_seen",
        "script_diagnostic",
        "check_overflow",
    ],
)
def test_unsafe_state_skips_inspection(field):
    project, mem = sample()
    project[field] = mem[field] = True
    assert not work._stale_review_note(
        project, mem, lambda *_: pytest.fail("unexpected inspection"), "en"
    )


@pytest.mark.parametrize(
    "change",
    [
        {"head": "new"},
        {"head": None},
        {"confirmed_summary": False},
        {"status": "failed", "head": "new"},
        {"status": "failed"},
        {"status": "unknown"},
        {"regression": True},
        {"assertion_failed": True},
        {"no_replay": True},
        {"partial_output": True},
        {"needs_summary": True},
    ],
)
def test_ambiguous_or_failed_receipt_takes_precedence(change):
    project, mem = sample()
    checks = project["check_evidence"]
    checks["other"] = {**checks["a"], **change}
    assert not work._stale_review_note(
        project, mem, lambda *_: pytest.fail("unexpected inspection"), "en"
    )


@pytest.mark.parametrize(
    "change",
    [
        {"head": "old"},
        {"command": "git status -s"},
        {"ok": False},
        {"exit": False},
        {"exit": 1},
        {"complete": False},
        {"background": True},
        {"changed_during_run": True},
        {"capture_incomplete": True},
        {"unverified": True},
        {"directory": "src"},
        {"timed_out": True},
    ],
)
def test_clean_inspections_only(change):
    receipt = {
        "command": STATUS,
        "head": "new",
        "ok": True,
        "exit": 0,
        "complete": True,
    }
    args = {"command": STATUS}
    assert work._clean_git_read(receipt, args, "new")
    assert not work._clean_git_read({**receipt, **change}, args, "new")
