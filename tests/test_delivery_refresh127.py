"""Reproduce an obsolete delivery reminder through the actual controller."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work


def run_case(monkeypatch, tmp_path, mode):
    home = tmp_path / "home"
    home.mkdir()
    root = tmp_path / "project"
    root.mkdir()
    monkeypatch.chdir(root)
    for name in list(os.environ):
        if name.startswith(("GIT_", "HF_TOKEN")) or name == "EMAIL":
            monkeypatch.delenv(name)
    monkeypatch.setenv("BIRD_API_KEY", "meter-fixture")
    monkeypatch.setenv("HOME", str(home))

    def git(*args):
        return subprocess.check_output(["git", *args], text=True, timeout=10).strip()

    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("value = 1\n")
    Path("test_calc.py").write_text(
        "import unittest, calc\nclass Test(unittest.TestCase):\n"
        "    def test_value(self): self.assertEqual(calc.value, 3)\n"
    )
    git("add", "--", "calc.py", "test_calc.py")
    git(
        "-c",
        "user.name=Seed",
        "-c",
        "user.email=seed@example.invalid",
        "commit",
        "-qm",
        "Initial",
    )
    baseline = git("rev-parse", "HEAD")
    actions = []
    calls = []
    first = renewed = False

    def edit(a, b):
        return (
            "project_edit",
            {
                "path": "calc.py",
                "edits": [{"old": f"value = {a}", "new": f"value = {b}"}],
            },
        )

    def read():
        return ("project_read", {"path": "test_calc.py"})

    def cmd(c):
        return ("project_run", {"command": c})

    script = [cmd("git switch -c demo"), edit(1, 2)]

    def send(client, url, payload, timeout):
        nonlocal first, renewed
        assert len(calls) < 42
        calls.append(1)
        recent = str(payload["messages"][-1].get("content"))
        if "Delivery review. Git still" in recent:
            assert not first
            first = True
            if mode == "shell":
                script.append(cmd("sed -i 's/2/3/' calc.py"))
            elif mode == "existing":
                script.append(
                    (
                        "project_write",
                        {
                            "path": "test_calc.py",
                            "content": Path("test_calc.py").read_text(),
                        },
                    )
                )
            elif mode == "identical":
                script.append(
                    ("project_write", {"path": "calc.py", "content": "value = 2\n"})
                )
            elif mode == "revert":
                script.extend([edit(2, 3), edit(3, 2)])
            elif mode == "append":
                script.append(
                    (
                        "project_write",
                        {"path": "calc.py", "content": "# comment\n", "append": True},
                    )
                )
            elif mode == "write":
                script.append(
                    ("project_write", {"path": "extra.py", "content": "value = 3\n"})
                )
            elif mode != "unchanged":
                script.append(edit(2, 3))
            if mode == "external":
                script.append(cmd("echo other > untracked.txt"))
            if mode == "commit":
                script.append(
                    (
                        "project_commit",
                        {"paths": ["calc.py"], "message": "Update calculation"},
                    )
                )
            if mode in ("idle", "idle_blocked", "idle_disable"):
                script.extend([read()] * 18)
        if "Delivery changed since review." in recent:
            assert first and not renewed
            renewed = True
            script.clear()
            if mode in ("normal", "idle"):
                script.extend(
                    [
                        cmd("git diff --stat"),
                        cmd("python3 -m unittest -q test_calc.py"),
                        (
                            "project_commit",
                            {"paths": ["calc.py"], "message": "Update calculation"},
                        ),
                    ]
                )
            elif mode == "ignore":
                script.append(edit(3, 4))
        if not script:
            return {
                "choices": [
                    {
                        "message": {"content": "Review requested."},
                        "finish_reason": "stop",
                    }
                ]
            }
        name, args = script.pop(0)
        fn = {
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [fn]}, "finish_reason": "tool_calls"}
            ]
        }

    results = []
    session = cli.session

    def inspect(*a, **kw):
        report = session(*a, **kw)
        results.append(report)
        return report

    run = work.Loop.run

    def controller(self, *a, **kw):
        if mode in ("blocked", "idle_blocked"):
            self.policy.end_gates = 1
        if mode in ("disable", "idle_disable"):
            self.live.pop("refresh_delivery", None)
        return run(self, *a, **kw)

    execute = cli.Project.execute

    def dispatch(self, name, args):
        actions.append(name)
        return execute(self, name, args)

    monkeypatch.setattr(cli, "session", inspect)
    monkeypatch.setattr(cli.Project, "execute", dispatch)
    monkeypatch.setattr(work.Loop, "run", controller)
    monkeypatch.setattr(cli, "_post_completion", send)
    task, trace = tmp_path / "task", tmp_path / "trace.json"
    task.write_text(
        "Fix calc on a new branch from main, run unittest and commit your changes."
    )
    code = cli.main(
        [
            "--isolated",
            "--external-limits",
            "--trajectory",
            str(trace),
            "--task-file",
            str(task),
            "--base-url",
            "https://meter.invalid/v1",
        ]
    )
    assert git("rev-parse", "main") == baseline and first
    return {
        "code": code,
        "stop": results[0]["stop"],
        "renewed": renewed,
        "calls": len(calls),
        "actions": actions,
        "committed": git("rev-parse", "HEAD") != baseline,
        "clean": not git("status", "--porcelain"),
        "counters": results[0]["work_counters"],
    }


@pytest.mark.parametrize(
    "mode",
    [
        "normal",
        "idle",
        "write",
        "disable",
        "idle_disable",
        "existing",
        "identical",
        "revert",
        "append",
        "ignore",
        "unchanged",
        "blocked",
        "idle_blocked",
        "shell",
        "external",
        "commit",
    ],
)
def test_delivery_after_edit(monkeypatch, tmp_path, mode):
    result = run_case(monkeypatch, tmp_path, mode)
    assert result["renewed"] == (mode in ("normal", "idle", "ignore", "write"))
    assert result["counters"].get("refreshed_review", 0) == int(result["renewed"])
    assert result["counters"]["finish_review"] == 1
    assert result["counters"]["gates"] <= (
        1 if mode in ("blocked", "idle_blocked") else 2
    )
    if mode in ("normal", "idle"):
        assert result["clean"] and result["committed"] and result["code"] == 0
        assert result["actions"].count("project_commit") == 1
    elif mode != "commit":
        assert not result["committed"] and result["code"] != 0
        assert "project_commit" not in result["actions"]
