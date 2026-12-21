"""Fresh offline Git repositories, actual unittest runs, scripted tool proposals."""

import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli

TASK = "Fix rate so rate(3)=4. Add a regression test. Run unittest. Commit."
RUN = "python3 -m unittest -q"
COMMIT = "git add -- app.py test_value.py && git commit -m 'Save change'"
BROKEN = "def rate(n): return n+2\n"
FIXED = "def rate(n): return n+1\n"
BODY = (
    "import unittest\n"
    "class Test(unittest.TestCase):\n"
    "    def test_value(self): self.assertEqual(rate(3), 4)\n"
)
COPY = FIXED + BODY
IMPORTED = "from app import rate\n" + BODY


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in list(os.environ):
        if name.startswith("GIT_") or name in (
            "EMAIL",
            "XDG_CONFIG_HOME",
            "PYTHONPATH",
        ):
            monkeypatch.delenv(name)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Local")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.invalid")

    def git(*args):
        return subprocess.check_output(["git", *args], text=True, timeout=10).strip()

    git("init", "-q", "-b", "main")
    # Project.rpc deliberately isolates the worker from the parent Git identity.
    git("config", "--local", "user.name", "Local")
    git("config", "--local", "user.email", "test@example.invalid")
    Path("app.py").write_text("def rate(n): return 0\n")
    git("add", "app.py")
    git("commit", "-qm", "seed")
    # Inspect the real worker's exit code and revision. Never simulate a pass.
    rpc = cli.Project.rpc
    git.checks = []

    def observe(self, name, args):
        result = rpc(self, name, args)
        if name == "project_run" and args["command"] == RUN:
            git.checks.append((result["head"], result["exit"]))
        return result

    monkeypatch.setattr(cli.Project, "rpc", observe)
    return git


def check_actual_rate():
    # Independent black-box check after the model session, outside unittest.
    return subprocess.run(
        ["python3", "-B", "-c", "from app import rate; assert rate(3)==4"],
        stderr=subprocess.DEVNULL,
        timeout=10,
        check=False,
    ).returncode


def play(implementation, test, *, repair=False):
    prompts = []
    replies = [
        ("project_write", {"path": "app.py", "content": implementation}),
        ("project_write", {"path": "test_value.py", "content": test}),
        ("project_run", {"command": RUN}),
        ("project_run", {"command": COMMIT}),
    ]
    repaired = False

    def send(payload, timeout):
        nonlocal repaired
        prompt = payload["messages"][-1].get("content", "")
        prompts.append(prompt)
        assert len(prompts) <= 16
        if repair and not repaired and "local definition" in prompt.lower():
            repaired = True
            replies[:] = [
                ("project_write", {"path": "test_value.py", "content": IMPORTED}),
                ("project_run", {"command": RUN}),
                (
                    "project_run",
                    {"command": COMMIT.replace("Save change", "Exercise app")},
                ),
            ]
        if not replies:
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }
        name, args = replies.pop(0)
        call = {
            "id": f"tool{len(prompts)}",
            "type": "function",
            "function": {"name": name, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    outcome = cli.session(
        TASK,
        model="fixture",
        effort="default",
        prefix=[],
        transport=send,
        external_limits=True,
    )
    return outcome, [p for p in prompts if "local definition" in p.lower()]


def test_local_substitute_does_not_establish_actual_behavior(repo):
    outcome, _ = play(BROKEN, COPY)
    assert outcome["stop"] == "answer"
    assert len(repo.checks) == 1 and repo.checks[0][1] == 0
    assert check_actual_rate() != 0
    assert "local definition" in outcome["outstanding"].lower()


def test_real_import_exposes_the_broken_implementation(repo):
    outcome, notes = play(BROKEN, IMPORTED)
    assert check_actual_rate() != 0
    assert repo.checks and repo.checks[0][1] != 0
    assert not notes and "local definition" not in outcome["outstanding"].lower()
    assert "failed" in outcome["outstanding"].lower()


def test_real_import_of_the_corrected_implementation(repo):
    outcome, notes = play(FIXED, IMPORTED)
    assert check_actual_rate() == 0
    assert not notes and not outcome["outstanding"] and outcome["stop"] == "answer"
    assert repo("rev-list", "--count", "HEAD") == "2" and not repo("status", "--short")


def test_independent_local_function_is_not_a_substitute(repo):
    test = "def expected(n): return n+1\n" + IMPORTED.replace(
        "rate(3), 4", "rate(3), expected(3)"
    )
    outcome, notes = play(FIXED, test)
    assert check_actual_rate() == 0
    assert not notes and not outcome["outstanding"] and outcome["stop"] == "answer"
    assert repo("rev-list", "--count", "HEAD") == "2" and not repo("status", "--short")


def test_importing_real_code_then_retesting_on_new_revision_discharges_warning(repo):
    outcome, notes = play(FIXED, COPY, repair=True)
    assert len(notes) == 1
    assert len(repo.checks) == 2
    assert repo.checks[0][0] != repo.checks[1][0]
    assert all(code == 0 for _, code in repo.checks)
    assert Path("test_value.py").read_text() == IMPORTED
    assert check_actual_rate() == 0
    assert not outcome["outstanding"] and outcome["stop"] == "answer"
    assert repo("show", "HEAD:test_value.py") == IMPORTED.strip()
    assert not repo("status", "--short")


@pytest.mark.parametrize("full", [True, False])
def test_real_focused_green_leaves_full_request_open(repo, monkeypatch, full):
    import sys

    monkeypatch.setattr(
        sys.modules[__name__],
        "TASK",
        "Fix rate. Run the entire unittest suite. Commit."
        if full
        else "Fix rate. Run unittest test_value.Test.test_value. Commit.",
    )
    monkeypatch.setattr(
        sys.modules[__name__],
        "RUN",
        "python3 -m unittest -q test_value.Test.test_value",
    )
    outcome, _ = play(FIXED, IMPORTED)
    assert repo.checks and repo.checks[0][1] == 0
    assert check_actual_rate() == 0
    assert ("full requested suite" in outcome["outstanding"]) is full
    if not full:
        assert not outcome["outstanding"]
