"""Git delivery is not evidence that a requested behavior was observed."""

import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli

SAVE = "git add -- report.py && git commit -m 'Save this change'"
CHECK = "python3 -B -c 'import report; assert report.value == 2'"
ASK = "Fix the calculation. Test each path. Commit locally."
NOTE = "The saved result needs an independent check."
GAP = "The requested tests remain unverified."


def session(tmp_path, monkeypatch, actions, task=ASK, *, external=True):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Local")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "Local")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "test@example.invalid")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "test@example.invalid")
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")

    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    # Project.rpc deliberately isolates the worker from the parent Git identity.
    git("config", "--local", "user.name", "Local")
    git("config", "--local", "user.email", "test@example.invalid")
    Path("report.py").write_text("value = 1\n")
    git("add", "report.py")
    git("commit", "-qm", "seed")
    turns = iter(actions)
    prompts, calls = [], []
    rpc = cli.Project.rpc

    def record(self, name, args):
        if name == "project_run":
            calls.append(args["command"])
        return rpc(self, name, args)

    monkeypatch.setattr(cli.Project, "rpc", record)

    def model(payload, timeout):
        prompts.append(payload["messages"][-1].get("content", ""))
        assert len(prompts) <= len(actions) + 4
        step = next(turns, "done")
        if step == "done":
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }
        if step == "edit":
            name, args = (
                "project_write",
                {"path": "report.py", "content": "value = 2\n"},
            )
        else:
            name, args = "project_run", {"command": step}
        call = {
            "id": "tool",
            "type": "function",
            "function": {"name": name, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    result = cli.session(
        task,
        transport=model,
        model="fixture",
        effort="default",
        prefix=[],
        external_limits=external,
    )
    assert calls == [x for x in actions if x not in ("edit", "done")]
    assert git("rev-list", "--count", "HEAD") == "2" and git("status", "--short") == ""
    return result, [p for p in prompts if NOTE in p or GAP in p]


@pytest.mark.parametrize(
    "before", [[], ["ls"], ["pwd"], ["cat report.py"], ["git status"], ["true"]]
)
def test_explicit_manual_request_does_not_conflate_git_or_displays_with_checks(
    tmp_path, monkeypatch, before
):
    result, prompts = session(tmp_path, monkeypatch, ["edit", *before, SAVE])
    assert len(prompts) == 1 and GAP in prompts[0]
    assert GAP in result["outstanding"] == result["answer"]


def test_a_check_before_the_edit_is_stale(tmp_path, monkeypatch):
    prior = CHECK.replace("== 2", "== 1")
    result, prompts = session(tmp_path, monkeypatch, [prior, "edit", SAVE])
    assert len(prompts) == 1 and GAP in result["outstanding"]


def test_model_can_choose_a_single_new_check_after_first_answer(tmp_path, monkeypatch):
    result, prompts = session(tmp_path, monkeypatch, ["edit", SAVE, "done", CHECK])
    assert len(prompts) == 1 and GAP in prompts[0]
    assert not result["outstanding"]


@pytest.mark.parametrize(
    "task", [ASK, "Implement the calculation.", "Fix the calculation. Commit."]
)
def test_a_check_before_the_save_is_not_replayed(tmp_path, monkeypatch, task):
    result, prompts = session(tmp_path, monkeypatch, ["edit", CHECK, SAVE], task)
    assert not prompts and not result["outstanding"]


@pytest.mark.parametrize(
    "task", ["Implement the calculation.", "Fix the calculation. Commit."]
)
def test_optional_gap_is_advice_only_even_if_model_declines(
    tmp_path, monkeypatch, task
):
    result, prompts = session(tmp_path, monkeypatch, ["edit", SAVE], task)
    assert len(prompts) == 1 and NOTE in prompts[0]
    assert not result["outstanding"]


@pytest.mark.parametrize(
    "task",
    [
        "Fix the calculation. Do not run tests.",
        "Fix the calculation. Commit without tests.",
    ],
)
def test_optional_check_suppressed_by_restrictions(tmp_path, monkeypatch, task):
    result, prompts = session(tmp_path, monkeypatch, ["edit", SAVE], task)
    assert not prompts and not result["outstanding"]


@pytest.mark.parametrize(
    "command",
    [
        SAVE,
        "git add . && git commit -m initial",
        'git add -A && git commit -m "Save file"',
        "git add -- x y && git commit -m fix -- x y",
        "git add file.py&&git commit -m save",
    ],
)
def test_literal_pair_is_an_absence_signal_only(command):
    from birds.canvas import work_evidence

    receipt = {
        "head": "current",
        "complete": True,
        "ok": True,
        "exit": 0,
        "command": command,
    }
    assert cli._git_save_pair(command)
    assert not work_evidence.probe(receipt) and not work_evidence.replayable(receipt)


@pytest.mark.parametrize(
    "command",
    [
        None,
        "",
        "git add .",
        "git commit -m yes",
        "git add . && pytest && git commit -m yes",
        SAVE + " && pytest",
        "git add . && git commit -m '$(pytest)'",
        "git add . && git commit -m 'run && test'",
        "git add . && git commit --dry-run -m test",
        "git add --pathspec-from-file=list && git commit -m ok",
        "git add . && git commit -m ok\npytest",
        "git add . || git commit -m ok",
        "git add . && git commit -m unclosed'",
        SAVE + " | tail",
        "git add . && git commit -m " + "a" * 1025,
    ],
)
def test_ambiguous_commands_do_not_activate_the_advisory(command):
    assert not cli._git_save_pair(command)


def test_one_pipeline_including_a_check_must_not_be_replayed(tmp_path, monkeypatch):
    result, prompts = session(tmp_path, monkeypatch, ["edit", CHECK + " && " + SAVE])
    assert not prompts and not result["outstanding"]


def test_restricted_task_does_not_prompt_an_optional_check(tmp_path, monkeypatch):
    result, prompts = session(
        tmp_path,
        monkeypatch,
        ["edit", SAVE],
        "Fix the calculation. Check if permitted. Commit.",
    )
    assert not prompts and not result["outstanding"]


def test_optional_check_suppressed_outside_external_protocol(tmp_path, monkeypatch):
    result, prompts = session(
        tmp_path,
        monkeypatch,
        ["edit", SAVE],
        "Fix the calculation. Commit.",
        external=False,
    )
    assert not prompts and not result["outstanding"]
