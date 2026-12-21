"""Simulated tool calls with temporary Git and real unittest workers. No inference."""

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from test_test_progress124 import growing, views

from birds import standalone as cli
from birds.canvas import work_evidence as rules

NOTE = "The saved change since the first delivery review"
CHECK = "python3 -m unittest -q test_counter"


@pytest.mark.parametrize("scenario", ["standard", "unchanged", "failed", "committed"])
def test_cli_refresh(tmp_path, monkeypatch, scenario):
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

    plan = [run("git switch -c demo"), edit("value = 1", "value = 2"), None]
    if scenario != "unchanged":
        plan.append(edit("value = 2", "value = 30"))
    if scenario == "failed":
        plan.append(run("python3 -m unittest -q test_limit"))
    if scenario == "committed":
        plan.append(
            ("project_commit", {"paths": ["counter.py"], "message": "Adjust value"})
        )
    filters = [f"{CHECK} 2>&1 | tail -n {n}" for n in range(3, 8)]
    plan.extend(run(cmd) for cmd in filters)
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
        current = plan.pop(0) if plan else None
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
    assert "Delivery review. Git still" in turns[3]
    assert [cmd for cmd in executions if "tail" in cmd] == filters
    assert git("rev-parse", "main") == base
    assert (git("rev-parse", "HEAD") != base) is (scenario == "committed")
    assert counts["gates"] <= 2 and counts["finish_review"] == 1
    assert counts["open_checks"] >= len(filters)
    if scenario == "standard":
        assert [i + 1 for i, t in enumerate(turns) if NOTE in t] == [9]
        assert counts["filter_review"] == 1 and counts["refreshed_review"] == 1
    else:
        assert all(NOTE not in t for t in turns)
        if scenario == "failed":
            assert counts["failed_here"] == 1


@pytest.mark.parametrize("reply", [True, False, "after_commit", None])
def test_one_attempt_on_revised_files_only(reply):
    p = views()
    before = copy.deepcopy(p)
    mem = {"finish_review": 1, "filter_review_attempt": 1, "filter_review": 1}
    calls = []

    def inspect(head):
        calls.append(head)
        return reply

    assert not rules.review_test_progress(p, mem, inspect)
    assert not calls
    note = rules.review_test_progress(p, mem, inspect, revised=True)
    assert bool(note) == (reply is True)
    assert "private" not in note
    assert not rules.review_test_progress(p, mem, inspect, revised=True)
    assert calls == ["after"] and p == before
    assert mem["filter_review"] == 1 + int(reply is True)


@pytest.mark.parametrize(
    "case",
    [
        "green",
        "few",
        "unverified",
        "prior_failure",
        "current_failure",
        "regression",
        "overflow",
    ],
)
def test_failed_or_ambiguous_evidence_is_never_reclassified(case):
    p = growing() if case == "green" else views(3 if case == "few" else 4)
    if case == "unverified":
        p["last_run"]["unverified"] = True
    if "failure" in case:
        p["check_evidence"]["broken"] = {
            "head": "before" if case == "prior_failure" else "after",
            "status": "failed",
            "runner": "pytest",
        }
    if case == "regression":
        next(iter(p["check_evidence"].values()))["regression"] = True
    if case == "overflow":
        p["check_overflow"] = 1
    mem = {"finish_review": 1}
    old = copy.deepcopy(p)
    assert not rules.review_test_progress(
        p, mem, lambda _: pytest.fail("unexpected inspection"), revised=True
    )
    assert p == old and mem == {"finish_review": 1}


@pytest.mark.parametrize("flag", ["reserved_suite", "cuts", "external_revision_seen"])
def test_delivery_keeps_existing_review_guards(flag):
    project = views()
    mem = {"finish_review": 1, flag: 1}
    project[flag] = True
    assert not rules.review_test_progress(
        project, mem, lambda _: pytest.fail("unexpected inspection"), revised=True
    )
    assert not mem.get("revised_filter_attempt")
