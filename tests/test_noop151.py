"""No inference. Use scripted model calls and local Git/unittest in a disposable copy."""

import json
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work

NOTE = "Two matching results confirmed this module only."
CHECK = "python3 -m unittest -q test_widget.py"


def capture(monkeypatch):
    commands = []
    execute = cli.Project.execute

    def fresh_clock(self, name, args):
        result = execute(self, name, args)
        if name == "project_run":
            commands.append(args["command"])
            if " -m unittest " in args["command"]:
                result = re.sub(
                    r"Ran 1 test in [\d.]+s",
                    f"Ran 1 test in 0.{len(commands):03}s",
                    result,
                )
        return result

    monkeypatch.setattr(cli.Project, "execute", fresh_clock)
    return commands


@pytest.mark.parametrize("interactive", [False, True])
def test_same_requests_never_replay_or_override_a_live_operator(
    monkeypatch, interactive
):
    commands = capture(monkeypatch)
    prompts = []
    original = cli.session
    loop = work.Loop.run
    token = "unit-test-152"
    if interactive:

        def steer(self, *args, **kwargs):
            self.steer = token
            return loop(self, *args, **kwargs)

        monkeypatch.setattr(work.Loop, "run", steer)

    def watch(*a, transport, **kwargs):
        def send(payload, timeout):
            prompts.append(str(payload["messages"][-2:]))
            if interactive and len(prompts) == 9:
                assert work.STEER.deliver(
                    token, {"id": "new", "text": "Review the current changes."}
                )
            return transport(payload, timeout)

        return original(*a, transport=send, **kwargs)

    monkeypatch.setattr(cli, "session", watch)
    fixture = runpy.run_path(
        str(Path(__file__).with_name("test_module_progress133.py"))
    )
    result = fixture["simulate"]("identical")
    assert result["tracked_checks"] == 1 and result["test_scope_progress"] == 0
    assert sum(" -m unittest " in c for c in commands) == 2
    if interactive:
        assert all(NOTE not in p for p in prompts)
        assert any("Review the current changes" in p for p in prompts)
        assert "git status --short" in commands
    else:
        assert result["stop"] == "no_progress" and result["calls"] == 10
        assert result["runs_refused"] == 5 and result["runs"] == 3
        assert any(NOTE in p for p in prompts)
        assert any("Delivery review" in p for p in prompts)


def test_git_another_module_and_later_edit_remain_possible(monkeypatch, tmp_path):
    commands = capture(monkeypatch)
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    env = {
        "HOME": str(tmp_path),
        "LANG": "C.UTF-8",
        "GIT_CONFIG_NOSYSTEM": "1",
        "PATH": f"{Path(sys.executable).parent}:{os.defpath}",
        "PYTHONDONTWRITEBYTECODE": "1",
    }

    def git(*args):
        return subprocess.check_output(
            ["git", *args], env=env, text=True, timeout=8
        ).strip()

    git("init", "-q", "-b", "main")
    Path("widget.py").write_text("value = 1\n")
    for x in ("widget", "second"):
        Path(f"test_{x}.py").write_text(
            "import unittest, widget\nclass Test(unittest.TestCase):\n def test_limit(self): self.assertGreater(widget.value,1)\n"
        )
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
    start = git("rev-parse", "HEAD")

    def command(cmd):
        return "project_run", {"command": cmd}

    def edit(x, y):
        return "project_edit", {
            "path": "widget.py",
            "edits": [{"old": f"value = {x}", "new": f"value = {y}"}],
        }

    other = CHECK.replace("widget", "second")
    plan = [
        command("git switch -c update"),
        edit(1, 2),
        *([command(CHECK)] * 6),
        command("git status --short"),
        command(other),
        edit(2, 3),
        command(CHECK),
        command(other),
        command("git diff --stat"),
        ("project_commit", {"paths": ["widget.py"], "message": "Update value"}),
    ]
    prompts = []

    def send(payload, timeout):
        prompts.append(str(payload["messages"][-2:]))
        if not plan:
            return {
                "choices": [
                    {
                        "message": {"content": "Review requested."},
                        "finish_reason": "stop",
                    }
                ]
            }
        name, args = plan.pop(0)
        call = {
            "id": f"s{len(prompts)}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)},
        }
        return {
            "choices": [
                {"finish_reason": "tool_calls", "message": {"tool_calls": [call]}}
            ]
        }

    report = cli.session(
        "Update widget to 3 on a new branch from main, run unittest and commit your changes.",
        model="fixture",
        effort="high",
        prefix=["env", "-i", *(f"{k}={v}" for k, v in env.items())],
        transport=send,
        external_limits=True,
        context_window=1048576,
        max_output_tokens=393216,
    )
    assert not plan and report["stop"] == "answer"
    assert commands.count(CHECK) == 3 and commands.count(other) == 2
    assert "git status --short" in commands and "git diff --stat" in commands
    assert "Delivery review" in prompts[8] and NOTE in prompts[8]
    assert report["work_counters"]["runs_refused"] == 4
    assert git("rev-parse", "main") == start and git("rev-parse", "HEAD") != start
    assert not git("status", "--short")
