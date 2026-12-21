"""Fresh reviews across real index transitions, preserving repeat guards."""

import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli

STATUS = "git status --short"
ADD = "git add -- sample.py"
SAVE = ADD + " && git commit -m stage"


@pytest.fixture
def checkout(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv("GIT_" + role + "_NAME", "Local")
        monkeypatch.setenv("GIT_" + role + "_EMAIL", "local@example.invalid")

    def git(*args):
        return subprocess.check_output(["git", *args], text=True, timeout=8)

    git("init", "-q", "-b", "main")
    # Project.rpc deliberately isolates the worker from the parent Git identity.
    git("config", "--local", "user.name", "Local")
    git("config", "--local", "user.email", "local@example.invalid")
    Path("sample.py").write_text("value = 1\n")
    git("add", "sample.py")
    git("commit", "-qm", "base")
    Path("sample.py").write_text("value = 2\n")
    return git


def run(monkeypatch, plan, *, external=True):
    observed, requests = [], []
    rpc = cli.Project.rpc

    def execute(self, name, args):
        outcome = rpc(self, name, args)
        if name == "project_run":
            observed.append((args["command"], outcome["output"], outcome["head"]))
        return outcome

    def step(payload, timeout):
        i = len(requests)
        requests.append(i)
        assert i < len(plan) + 4
        if i >= len(plan):
            msg = {"content": "End."}
        else:
            tool = {"name": "project_run", "arguments": {"command": plan[i]}}
            msg = {
                "tool_calls": [{"id": f"a{i}", "type": "function", "function": tool}]
            }
        return {
            "choices": [
                {
                    "message": msg,
                    "finish_reason": "stop" if "content" in msg else "tool_calls",
                }
            ]
        }

    monkeypatch.setattr(cli.Project, "rpc", execute)
    report = cli.session(
        "Review the repository and save the selected change.",
        prefix=[],
        transport=step,
        model="fixture",
        effort="high",
        external_limits=external,
    )
    return observed, report["work_counters"]


@pytest.mark.parametrize("external", [True, False])
@pytest.mark.parametrize(
    "query,mutation",
    [
        (STATUS, ADD),
        (STATUS, SAVE),
        ("git diff --stat", ADD),
        ("git diff --cached --stat", ADD),
        ("git diff --staged", ADD),
    ],
)
def test_review_again_after_real_mutation(
    checkout, monkeypatch, query, mutation, external
):
    plan = [query, query, mutation, query]
    seen, counts = run(monkeypatch, plan, external=external)
    assert [a for a, _, _ in seen] == plan
    assert len({h for _, _, h in seen}) == 1
    assert seen[0][1] == seen[1][1] != seen[-1][1] == checkout(*query.split()[1:])
    assert not counts["runs_refused"]
    assert checkout("rev-list", "--count", "HEAD").strip() == (
        "2" if mutation == SAVE else "1"
    )


@pytest.mark.parametrize(
    "other",
    [
        "git diff --stat",
        "git add -- missing.py",
        "true",
        ADD,
        "echo git_position_changed",
    ],
)
def test_failed_unrelated_or_noop_cannot_refresh(checkout, monkeypatch, other):
    if other == ADD:
        checkout("add", "sample.py")
    seen, counts = run(monkeypatch, [STATUS, STATUS, other, STATUS])
    assert [c for c, _, _ in seen] == [STATUS, STATUS, other]
    assert counts["runs_refused"] == counts["refused_repeat"] == 1


@pytest.mark.parametrize(
    "other", ["echo test", "cat sample.py", "git add -- sample.py", "git log -1"]
)
def test_no_repeat_credit_for_other_commands(checkout, monkeypatch, other):
    change = "git commit -m stage" if other == ADD else ADD
    seen, counts = run(monkeypatch, [other, other, change, other])
    assert [c for c, _, _ in seen] == [other, other, change]
    assert counts["runs_refused"] == counts["refused_repeat"] == 1


def test_new_review_still_has_repeat_guard(checkout, monkeypatch):
    plan = [STATUS, STATUS, ADD, STATUS, STATUS, STATUS]
    seen, counts = run(monkeypatch, plan)
    assert [c for c, _, _ in seen] == plan[:-1]
    assert counts["refused_repeat"] == counts["runs_refused"] == 1


def test_git_change_does_not_reset_idle_limit(checkout, monkeypatch):
    plan = [STATUS, STATUS] + [f"echo n{i}" for i in range(5)] + [ADD, STATUS]
    seen, counts = run(monkeypatch, plan)
    assert [c for c, _, _ in seen] == plan[:-1]
    assert counts["refused_idle"] == counts["runs_refused"] == 1


@pytest.mark.parametrize("stage", [True, False])
def test_counters_do_not_change_guard_totals(checkout, monkeypatch, stage):
    plan = [STATUS, STATUS, ADD if stage else "pwd", STATUS] + [
        f"echo ok{i}" for i in range(10)
    ]
    seen, counts = run(monkeypatch, plan)
    assert len(seen) == 8
    assert counts.get("refused_repeat", 0) == int(not stage)
    assert counts["refused_idle"] == 6 - int(not stage)
    assert (
        sum(v for k, v in counts.items() if k.startswith("refused_"))
        == counts["runs_refused"]
        == 6
    )
