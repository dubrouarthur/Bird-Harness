"""Committed and uncommitted changes share verification duties."""

from pathlib import Path

import pytest

from birds import standalone as cli

CHECK = "python3 -B -c 'import calc; assert calc.result(3) == 4'"
ASK = "Fix calc. Test each path."
GAP = "The requested tests remain unverified."


def session(tmp_path, monkeypatch, actions, task=ASK):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    Path("calc.py").write_text("def result(n): return n + 2\n")
    turns = iter(actions)
    prompts, calls = [], []
    rpc = cli.Project.rpc

    def record(self, name, args):
        if name == "project_run":
            calls.append(args["command"])
        return rpc(self, name, args)

    def send(payload, timeout):
        prompts.append(payload["messages"][-1].get("content", ""))
        assert len(prompts) <= len(actions) + 4
        action = next(turns, "end")
        if action == "end":
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }
        if action == "edit":
            name, args = (
                "project_write",
                {"path": "calc.py", "content": "def result(n): return n + 1\n"},
            )
        else:
            name, args = "project_run", {"command": action}
        tool = {
            "id": f"call{len(prompts)}",
            "type": "function",
            "function": {"name": name, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}
            ]
        }

    monkeypatch.setattr(cli.Project, "rpc", record)
    result = cli.session(
        task,
        transport=send,
        model="fixture",
        effort="high",
        prefix=[],
        external_limits=True,
    )
    assert calls == [a for a in actions if a not in ("edit", "end")]
    return result, [p for p in prompts if GAP in p]


@pytest.mark.parametrize(
    "commands",
    [
        ["edit"],
        ["edit", "ls"],
        ["edit", "cat calc.py"],
        ["edit", "true"],
        ["edit", "pwd"],
        [CHECK.replace("== 4", "== 5"), "edit"],
    ],
)
def test_new_revision_still_needs_an_observation(tmp_path, monkeypatch, commands):
    result, feedback = session(tmp_path, monkeypatch, commands)
    assert len(feedback) == 1 and GAP in result["outstanding"] == result["answer"]
    assert "commit" not in result["answer"].lower()


def test_explicit_followup_counts_once(tmp_path, monkeypatch):
    result, feedback = session(tmp_path, monkeypatch, ["edit", "end", CHECK, "end"])
    assert len(feedback) == 1 and not result["outstanding"]


def test_no_replay_after_check(tmp_path, monkeypatch):
    result, feedback = session(tmp_path, monkeypatch, ["edit", CHECK])
    assert not feedback and not result["outstanding"]


@pytest.mark.parametrize(
    "task",
    [
        "Fix calc.",
        "Fix calc. Do not test each path.",
        "Fix calc. Test each path only after approval.",
        "Fix calc. Test each path if possible.",
        "Fix calc. Test the UI manually.",
        "Fix calc. Never run commands. Test each path.",
        "Fix calc. Test data must be retained.",
    ],
)
def test_no_inferred_request(tmp_path, monkeypatch, task):
    result, feedback = session(tmp_path, monkeypatch, ["edit"], task)
    assert not result["outstanding"] and not feedback


@pytest.mark.parametrize(
    "request_text",
    [
        "Corrige la fonction. Teste le résultat.",
        "Corrige la fonction. Teste chaque cas.",
        "Fix the calculation. Test both branches.",
    ],
)
def test_manual_gap_is_recorded_separately(tmp_path, monkeypatch, request_text):
    result, feedback = session(tmp_path, monkeypatch, ["edit"], request_text)
    assert len(feedback) == 1
    assert {
        k: v for k, v in result["work_counters"].items() if k.startswith("gap_")
    } == {"gap_test": 1}


def test_missing_commit_is_not_a_test_failure(tmp_path, monkeypatch):
    result, feedback = session(
        tmp_path, monkeypatch, [], "Fix the calculation. Commit locally."
    )
    assert not feedback and result["outstanding"]
    assert {
        k: v for k, v in result["work_counters"].items() if k.startswith("gap_")
    } == {"gap_git": 1}
