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
    if mode.startswith("probe-"):
        report = (
            '        with open("generated.txt", "w") as out: out.write("report")\n'
            if "report" in mode
            else ""
        )
        Path("test_calc.py").write_text(
            "import unittest, calc\nclass Test(unittest.TestCase):\n"
            "    def test_value(self):\n"
            + report
            + "        self.assertEqual(calc.value, 2)\n"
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
    seen_notices = set()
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

    if mode.startswith("probe-"):
        n = int(mode.split("-")[2])
        script += [cmd(f"echo inspection-{i}") for i in range(n - 1)]
        script += [cmd("python3 -m unittest -q test_calc.py")]
        if "committed" in mode:
            script += [
                (
                    "project_commit",
                    {"paths": ["calc.py"], "message": "Update calculation"},
                )
            ]
        script.extend([("project_read", {"path": "calc.py"})] * 18)

    def send(client, url, payload, timeout):
        nonlocal first, renewed
        assert len(calls) < 42
        for message in payload["messages"]:
            if message.get(
                "role"
            ) == "tool" and "Revision changed during this test." in str(
                message.get("content")
            ):
                seen_notices.add(message.get("tool_call_id"))
        calls.append(1)
        recent = str(payload["messages"][-1].get("content"))
        if "Delivery review. Git still" in recent:
            assert not first
            first = True
            if mode.startswith("probe-"):
                script.clear()
            elif mode == "shell":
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
        if mode.startswith("probe-reportrestricted"):
            self.live.pop("pre_edit_allowed", None)
        if mode.startswith("probe-limit"):
            self.policy.end_gates = 0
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
    assert git("rev-parse", "main") == baseline and (first or mode.startswith("probe-"))
    return {
        "code": code,
        "stop": results[0]["stop"],
        "first": first,
        "report": Path("generated.txt").is_file(),
        "notice": len(seen_notices),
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


@pytest.mark.parametrize(
    "mode,first,calls,reason",
    [
        ("probe-clean-7", True, 20, None),
        ("probe-report-7", True, 20, None),
        ("probe-clean-8", True, 21, None),
        ("probe-report-8", False, 20, "idle_review_shell"),
        ("probe-reportrestricted-8", False, 20, "idle_review_shell"),
        ("probe-limit-1", False, 13, "idle_review_budget"),
        ("probe-committed-1", False, 14, "idle_review_git"),
    ],
)
def test_idle_gate_probe(monkeypatch, tmp_path, mode, first, calls, reason):
    """Use a short repeated read. New substantial output would reset shell pressure."""
    r = run_case(monkeypatch, tmp_path, mode)
    counts = r["counters"]
    assert r["committed"] == ("committed" in mode)
    assert r["report"] == ("report" in mode)
    assert r["first"] == first and r["calls"] == calls
    assert r["stop"] == ("answer" if first else "no_progress")
    assert r["actions"].count("project_run") == 1 + int(mode.split("-")[2])
    assert r["actions"].count("project_commit") == int("committed" in mode)
    assert counts.get("runs_refused", 0) == 0
    assert (
        counts.get("open_checks", 0)
        == counts.get("stale_checks", 0)
        == int(r["report"])
    )
    assert (
        counts.get("test_change_notice", 0)
        == r["notice"]
        == int(mode.startswith("probe-report-"))
    )
    assert {k: v for k, v in counts.items() if k.startswith("idle_review_")} == (
        {reason: 1} if reason else {}
    )
