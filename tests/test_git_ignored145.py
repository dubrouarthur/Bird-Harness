"""Only a new editor-created source omitted from a requested commit-all needs this warning."""

import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli


@pytest.mark.parametrize(
    "mode",
    [
        "ignored",
        "untracked",
        "committed",
        "tracked",
        "cache",
        "deleted",
        "preexisting",
        "scoped",
    ],
)
def test_newly_saved_dependency_missing_at_head(tmp_path, monkeypatch, mode):
    monkeypatch.chdir(tmp_path)
    for key in list(os.environ):
        if key.startswith("GIT_") or key in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("HOME", str(tmp_path))

    def git(*args):
        return subprocess.check_output(["git", *args], text=True, timeout=8).strip()

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Local")
    git("config", "user.email", "local@example.invalid")
    helper = "__pycache__/helper.py" if mode == "cache" else "helper.py"
    if mode in {"tracked", "preexisting"}:
        Path(helper).write_text("value = 0\n")
        if mode == "tracked":
            git("add", "--", helper)
    Path("app.py").write_text("print(1)\n")
    ignored = mode not in {"untracked", "committed"}
    Path(".gitignore").write_text("helper.py\n" if ignored else "*.pyc\n")
    git("add", "--", "app.py", ".gitignore")
    git("commit", "-qm", "base")
    baseline = git("rev-parse", "HEAD")
    assert not git("status", "--porcelain")
    include = mode in {"committed", "tracked"}
    paths = "app.py helper.py" if include else "app.py"
    dependency = mode in {"ignored", "untracked", "committed", "tracked"}
    app = "from helper import value\nprint(value)\n" if dependency else "print(2)\n"

    def cmd(s):
        return "project_run", {"command": s}

    steps = [
        cmd("git switch -c topic"),
        ("project_write", {"path": "app.py", "content": app}),
        ("project_write", {"path": helper, "content": "value = 2\n"}),
    ]
    if mode == "deleted":
        steps.append(cmd("rm -- helper.py"))
    steps += [
        cmd("python3 -B app.py"),
        cmd("git add -- " + paths),
        cmd("git commit -m update -- " + paths),
        cmd("git status --short"),
    ]
    turns = iter(steps)
    messages = []

    def model(payload, timeout):
        messages.append(payload["messages"][-1].get("content") or "")
        assert len(messages) < 15
        turn = next(turns, None)
        if not turn:
            return {
                "choices": [
                    {
                        "message": {"content": "All changes committed."},
                        "finish_reason": "stop",
                    }
                ]
            }
        fn = {"name": turn[0], "arguments": turn[1]}
        tool = {"type": "function", "function": fn, "id": "a" + str(len(messages))}
        return {
            "choices": [
                {"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}
            ]
        }

    task = "Update app.py on a new branch from main and commit everything."
    if dependency:
        task = "Update app.py and helper.py on a new branch from main and commit everything."
    if mode == "scoped":
        task = "Update app.py on a new branch from main and commit it. Keep helper.py local."
    assert cli.commit_requested(task)
    result = cli.session(
        task,
        prefix=[],
        external_limits=True,
        model="fixture",
        effort="high",
        transport=model,
    )
    assert git("branch", "--show-current") == "topic"
    assert (
        git("rev-list", "--count", "HEAD") == "2"
        and git("rev-parse", "main") == baseline
    )
    assert git("show", "HEAD:app.py") == app.strip()
    if mode == "deleted":
        assert not Path(helper).exists()
    else:
        assert Path(helper).read_text() == "value = 2\n"
    assert (
        subprocess.check_output(
            ["python3", "-B", "app.py"], text=True, timeout=8
        ).strip()
        == "2"
    )
    assert bool(git("status", "--porcelain")) == (mode == "untracked")
    assert bool(git("ls-tree", "--name-only", "HEAD", "--", helper)) == include
    if include:
        assert git("show", "HEAD:" + helper) == "value = 2"
    if mode in {"ignored", "untracked"}:
        assert result["outstanding"] and result["outstanding"] == result["answer"], (
            result["answer"]
        )
        assert result["work_counters"].get("gap_git") == 1
        assert helper not in result["outstanding"]
    else:
        assert not result["outstanding"] and not result["work_counters"].get("gap_git")
