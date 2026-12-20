"""Finish checks use scripted tool receipts only. No shell, Git repository or model."""

import pytest

from birds import standalone
from birds.canvas import work_evidence

COMMIT = "git commit -m fix -- code.py"
TEST = "pytest -q"
PASS = "1 passed in 0.02s"
GAP = "The requested tests remain unverified."


def simulate(monkeypatch, task, actions, *, external=False, report=PASS, previous=False):
    head = committed = "r0"
    commands, prompts = [], []
    prefix = ["fake"]
    conversation = None
    if previous:
        conversation = {"worker": tuple(prefix), "model": "fixture"}
        args = {"command": TEST}
        work_evidence.observe(conversation, args, dict(args, head=head, ok=True, complete=True, exit=0), PASS)

    def rpc(self, kind, args):
        nonlocal head, committed
        if kind == "head":
            return {"head": head}
        if kind == "git_receipt":
            assert standalone.commit_requested(task)
            return {"head": head, "oid": ("1" if committed == "r0" else "2") * 40, "branch": "main",
                    "changed": committed != "r0", "status": "clean" if head == committed else "dirty"}
        if kind == "project_write":
            head = "r1"
            return {"head": head, "output": "Saved."}
        assert kind == "project_run"
        command = args["command"]
        commands.append(command)
        if command == COMMIT:
            committed = head
        output = report if command.startswith(("pytest", "python3 -m pytest")) else ""
        if command == "python3 -m unittest":
            output = "Ran 1 test in 0.02s\n\nOK\n"
        return {"head": head, "exit": 0, "timed_out": False, "output": output}

    def send(payload, timeout):
        index = len(prompts)
        assert index < len(actions) + 3
        action = actions[index] if index < len(actions) else "done"
        prompts.append(payload["messages"][-1].get("content", ""))
        if action == "done":
            return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}
        if action == "edit":
            name, args = "project_write", {"path": "code.py", "content": "changed"}
        else:
            name, args = "project_run", {"command": action}
        call = {"id": "test", "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session(task, transport=send, model="fixture", effort="default", prefix=prefix,
                                external_limits=external, conversation=conversation)
    assert commands == [a for a in actions if a not in ("done", "edit")]
    return result, [p for p in prompts if GAP in p]


@pytest.mark.parametrize("external", [False, True])
@pytest.mark.parametrize("actions", [
    ["edit", COMMIT, "done"], ["edit", "ls", COMMIT, "done"], ["edit", "pwd", COMMIT, "done"],
])
def test_committed_work_still_needs_test_evidence(monkeypatch, external, actions):
    result, reminders = simulate(monkeypatch, "Fix it and run the tests. Commit.", actions, external=external)
    assert len(reminders) == 1
    assert result["stop"] == "answer" and GAP in result["outstanding"] == result["answer"]
    assert ("Only Git commands" in result["answer"]) == (len(actions) == 3)


@pytest.mark.parametrize("actions", [[], ["ls"], ["pytest --collect-only"], ["python3 -m unittest"]])
def test_a_named_suite_needs_its_own_result_even_without_git(monkeypatch, actions):
    result, reminders = simulate(monkeypatch, "Lance pytest.", actions)
    assert len(reminders) == 1 and GAP in result["outstanding"]
    assert "commit" not in result["answer"].lower() + reminders[0].lower()


@pytest.mark.parametrize("external", [False, True])
def test_one_missing_check_can_be_completed_after_feedback(monkeypatch, external):
    result, reminders = simulate(monkeypatch, "Run the tests.", ["ls", "done", TEST, "done"], external=external)
    assert len(reminders) == 1 and not result["outstanding"]
    assert result["answer"] == "Done."


def test_review_does_not_invalidate_a_current_suite(monkeypatch):
    result, reminders = simulate(monkeypatch, "Exécute pytest et fais un commit.",
                                 ["edit", "python3 -m pytest -q", "git status", COMMIT, "done"])
    assert not reminders and not result["outstanding"]


def test_stale_evidence_keeps_the_existing_diagnostic_without_a_replay(monkeypatch):
    result, reminders = simulate(monkeypatch, "Run the tests.", ["pytest -q -k case", "edit", "done"])
    assert not reminders and "earlier revision" in result["outstanding"]


@pytest.mark.parametrize("actions", [[], [TEST]])
def test_a_new_request_needs_a_new_run_even_on_the_same_revision(monkeypatch, actions):
    result, reminders = simulate(monkeypatch, "Run pytest.", actions, previous=True)
    assert bool(result["outstanding"]) == bool(reminders) == (not actions)


@pytest.mark.parametrize("report", ["", "Everything is fine", "1 skipped in 0.01s", "1 failed in 0.03s"])
def test_zero_exit_with_no_positive_summary_is_not_a_pass(monkeypatch, report):
    result, _ = simulate(monkeypatch, "Run pytest.", [TEST], report=report)
    assert result["outstanding"] and result["answer"] != "Done."


@pytest.mark.parametrize("task", [
    "Do not run tests.", "Ne lance pas les tests.", "Run tests if feasible.", "If possible, run the tests.",
    "Exécute les tests si possible.", "Run tests (optional).", "Run tests unless unavailable.",
    "Run tests when possible.", "Run tests only after approval.", "Run a test server.",
    "Run pytest --help.", "Lance les tests s'ils sont disponibles.", "Run the tests manually.",
    "Explain how to run tests.", "Read the code.", "Add test fixtures.", "Test the UI manually.",
])
def test_ambiguous_or_conditional_requests_do_not_require_a_suite(monkeypatch, task):
    result, reminders = simulate(monkeypatch, task, ["ls", "done"])
    assert not reminders and not result["outstanding"]
