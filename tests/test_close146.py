"""Offline transcript check using the actual CLI, Git and unittest workers."""

import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import pytest

from birds import standalone as cli
from birds.canvas import work
from birds.canvas import work_evidence as rules


@pytest.mark.parametrize(
    ("sequence", "kind", "expected"),
    [
        ("repeat", "assertion", 2),
        ("new", "assertion", 3),
        ("new", "dependency", 3),
        ("overflow", "assertion", 3),
        ("partial", "assertion", 2),
    ],
)
def test_new_failure_can_veto_finish_once(
    sequence, kind, expected, tmp_path, monkeypatch
):
    work = tmp_path / "repo"
    work.mkdir()
    monkeypatch.chdir(work)
    env = {
        "PATH": f"{Path(sys.executable).parent}:{os.defpath}",
        "HOME": str(tmp_path),
        "LANG": "C.UTF-8",
        "GIT_CONFIG_NOSYSTEM": "1",
    }

    def git(*args):
        return subprocess.check_output(
            ["git", *args], env=env, text=True, timeout=10
        ).strip()

    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("value = 1\n")
    prefix = "import unittest, calc\nclass Test(unittest.TestCase):\n def test_value(self):\n"
    noise = "  print('x' * 30000)\n" if sequence == "partial" else ""
    bad = (
        "import unavailable_example_module146\n"
        if kind == "dependency"
        else prefix + noise + "  self.assertEqual(calc.value, 3)\n"
    )
    for i in range(1, 5):
        Path(f"test_bad{i}.py").write_text(bad)
    Path("test_ok.py").write_text(prefix + "  self.assertEqual(calc.value, 2)\n")
    git("add", "--", ".")
    git(
        "-c",
        "user.name=Sample",
        "-c",
        "user.email=user@example.invalid",
        "commit",
        "-qm",
        "Start",
    )

    def run(cmd):
        return "project_run", {"command": cmd}

    calls = [
        run("git switch -c update"),
        (
            "project_edit",
            {"path": "calc.py", "edits": [{"old": "value = 1", "new": "value = 2"}]},
        ),
        ("project_commit", {"paths": ["calc.py"], "message": "Update value"}),
    ]
    for i in {
        "repeat": [1, 2, 2],
        "new": [1, 2, 3],
        "overflow": [1, 2, 3, 4],
        "partial": [1, 2, 3],
    }[sequence]:
        calls.extend(
            [
                run(f"python3 -m unittest -q test_bad{i}"),
                run("python3 -m unittest -q test_ok"),
                run("git status --short"),
                None,
            ]
        )
    snapshots = []

    def send(payload, timeout):
        messages = payload["messages"]
        snapshots.append((messages[-1]["role"], messages[-1].get("content", "")))
        assert len(snapshots) < len(calls) + 8
        if len(snapshots) > len(calls) or calls[len(snapshots) - 1] is None:
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }
        name, args = calls[len(snapshots) - 1]
        call = {
            "id": f"tool{len(snapshots)}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    result = cli.session(
        "Fix calc on a new branch from main, run unittest and commit your changes.",
        model="fixture",
        effort="high",
        transport=send,
        prefix=["env", "-i", *(f"{k}={v}" for k, v in env.items())],
        trajectory=tmp_path / "trace.json",
        external_limits=True,
        context_window=1048576,
        max_output_tokens=393216,
    )
    notes = [body for role, body in snapshots if role == "user" and "Check #" in body]
    assert len(notes) == expected
    assert result["work_counters"]["gates"] == expected
    assert result["stop"] == "answer"
    assert git("rev-list", "--count", "HEAD") == "2"
    assert result["answer"] == result["outstanding"]
    assert git("status", "--short") == ""
    if sequence == "overflow":
        assert "Check #4" in result["outstanding"]
        assert not any("Check #4" in msg for msg in notes)
    if sequence in {"new", "overflow"}:
        assert sum("Check #3" in msg for msg in notes) == 1


@pytest.mark.parametrize("lang", ["fr", "en"])
@pytest.mark.parametrize(
    "case",
    [
        "current",
        "cancel",
        "inactive",
        "refused",
        "head",
        "cleared",
        "uncertain",
        "replayed",
        "copy",
        "partial",
        "exhausted",
        "disabled",
        "old",
        "overflow",
    ],
)
def test_late_failure_only_for_fresh_host_observations(lang, case):
    loop = object.__new__(work.Loop)
    loop.project = {"head": "now", "made": ["now"], "check_serial": 2}
    loop.policy = work.WorkPolicy(lang=lang)
    loop.tools = {"project_run": SimpleNamespace(origin="project", kind="exec")}
    loop.live = {"repo_milestones": True, "pre_edit_allowed": True}
    loop.lang = lang
    cancel = Event()
    mem = {"test_notice": "previous", "gates": loop.policy.end_gates, "runs_idle": 0}
    args = {"command": "pytest test_focus.py"}
    receipt = {**args, "complete": True, "exit": 1, "ok": False, "head": "now"}
    row = rules.observe(
        loop.project, args, receipt, "1 failed in 0.1s", long_repository=True
    )
    assert row["check_number"] == 3
    observations = [
        (deepcopy(row) if case == "copy" else row, {"content": "[Check #99]"})
    ]
    if case == "cancel":
        cancel.set()
    if case == "inactive":
        mem["runs_idle"] = loop.policy.runs_idle[1]
    if case == "refused":
        loop.live["pre_edit_allowed"] = False
    if case == "head":
        loop.project["head"] = "other"
    if case == "cleared":
        rules.observe(
            loop.project,
            args,
            {**receipt, "ok": True, "exit": 0},
            "1 passed",
            long_repository=True,
        )
    if case == "uncertain":
        loop.project["save_uncertain"] = True
    if case == "replayed":
        mem["gates"] += 1
    if case == "partial":
        row["partial_output"] = True
    if case == "exhausted":
        loop.policy.calls = loop.policy.tool_calls
    if case == "disabled":
        mem["gates"] = loop.policy.end_gates = 0
    if case == "overflow":
        loop.project["check_overflow"] = True
    before = deepcopy(loop.project)
    note = loop._late_failure_note(mem, observations, 3 if case == "old" else 2, cancel)
    assert loop.project == before
    if case == "current":
        assert ("Contrôle n°3" if lang == "fr" else "Check #3") in note
        assert "test_focus" not in note and "99" not in note
    else:
        assert not note
