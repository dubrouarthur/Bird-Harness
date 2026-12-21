"""Offline transcript check using the actual CLI, Git and unittest workers."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from birds import standalone as cli


@pytest.mark.parametrize("kind", ["assertion", "dependency", "oversized"])
def test_failed_module_followed_by_another_success_and_git_status(
    kind, tmp_path, monkeypatch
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
    noise = "  print('x' * 30000)\n" if kind == "oversized" else ""
    bad = (
        "import unavailable_example_module144\n"
        if kind == "dependency"
        else prefix + noise + "  self.assertEqual(calc.value, 3)\n"
    )
    Path("test_bad.py").write_text(bad)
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
        run("python3 -m unittest -q test_bad"),
        run("python3 -m unittest -q test_ok"),
        run("git status --short"),
    ]
    snapshots, tool_results = [], []

    def send(payload, timeout):
        messages = payload["messages"]
        tool_results.append(
            next(
                (
                    m.get("content", "")
                    for m in reversed(messages)
                    if m["role"] == "tool"
                ),
                "",
            )
        )
        snapshots.append((messages[-1]["role"], messages[-1].get("content", "")))
        assert len(snapshots) < len(calls) + 8
        if len(snapshots) > len(calls):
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
    assert git("rev-list", "--count", "HEAD") == "2"
    assert git("status", "--short") == ""
    assert result["stop"] == "answer"
    first, second, status = tool_results[4:7]
    assert "exit 1" in first and first.count("[Check #1]") == 1
    assert (
        "ModuleNotFoundError" if kind == "dependency" else "AssertionError"
    ) in first
    assert "exit 0" in second and "Ran 1 test" in second
    assert "exit 0" in status
    notes = [body for _, body in snapshots[7:] if "Check #1" in body]
    assert len(notes) == 1
    assert result["answer"] == result["outstanding"]
    for text in [notes[0], result["outstanding"]]:
        assert "Check #1" in text
        assert ("failure summary observed" in text) == (kind != "dependency")
        assert ("cause unconfirmed" in text) == (kind == "dependency")
        assert ("partial output" in text) == (kind == "oversized")
        assert "Check #2" not in text
        assert "unavailable_example_module144" not in text
