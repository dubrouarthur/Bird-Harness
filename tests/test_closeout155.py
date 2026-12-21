"""Exercise the real session loop with scripted transport and sandbox receipts."""

import pytest

from birds import standalone


UNIT = "python3 -m unittest -q"
PYTEST = "pytest -q"
TASK = "Change only code.py. Run python3 -m unittest -q and check edge cases. Do not commit."
NOTE = "A matching test passed on this saved revision."


def session(monkeypatch, actions, *, task=TASK, external=False, override=None):
    head = "r0"
    executed, prompts = [], []

    def rpc(self, kind, args):
        nonlocal head
        if kind == "head":
            return {"head": head}
        if kind == "git_receipt":
            assert standalone.commit_requested(task)
            return {"head": head, "oid": "1" * 40, "branch": "main", "changed": False,
                    "status": "clean" if head == "r0" else "dirty"}
        if kind == "project_write":
            executed.append("edit")
            head = f"r{len(executed)}"
            return {"head": head, "output": "Saved."}
        assert kind == "project_run"
        command = args["command"]
        executed.append(command)
        output = "Ran 1 test in 0.02s\n\nOK\n" if command == UNIT else "1 passed in 0.02s"
        result = {"head": head, "exit": 0, "timed_out": False, "output": output}
        if override and command == UNIT:
            result.update(override)
        return result

    def send(payload, timeout):
        i = len(prompts)
        assert i < len(actions) + 5
        prompts.append(payload["messages"][-1].get("content", ""))
        if i >= len(actions):
            return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}
        if actions[i] == "edit":
            name, args = "project_write", {"path": "code.py", "content": f"value = {i}"}
        else:
            name, args = "project_run", {"command": actions[i]}
        call = {"id": f"t{i}", "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session(task, transport=send, model="fixture", effort="default",
                                prefix=["fake"], external_limits=external)
    assert executed == actions
    return [i for i, prompt in enumerate(prompts) if NOTE in prompt], result


def test_advice_once_per_tested_save_preserves_follow_up_edits(monkeypatch):
    notes, result = session(monkeypatch, ["edit", UNIT, UNIT, "edit", UNIT])
    assert notes == [2, 5]
    assert result["answer"] == "Done." and not result["outstanding"]


def test_after_fresh_pytest(monkeypatch):
    notes, result = session(monkeypatch, ["edit", PYTEST], task="Fix it. Run pytest.")
    assert notes == [2] and not result["outstanding"]


@pytest.mark.parametrize("settings", [
    {"external": True}, {"task": "Fix it. Run pytest."}, {"task": "Edit it."},
    {"task": "Edit it. Run unittest. Commit."}, {"task": "Edit it. Test the app."},
    {"override": {"exit": 1}}, {"override": {"capture_incomplete": True}},
    {"override": {"timed_out": True}}, {"override": {"output": ""}},
    {"override": {"omitted": 15}}, {"override": {"checked_tail": True}},
    {"override": {"output": "Ran 0 tests in 0.02s\n\nOK\n"}},
])
def test_no_advice_outside_confirmed_local_check(monkeypatch, settings):
    notes, _ = session(monkeypatch, ["edit", UNIT], **settings)
    assert notes == []


def test_check_before_save_cannot_close_changed_revision(monkeypatch):
    notes, result = session(monkeypatch, ["pytest -q -k case", "edit"], task="Run pytest.")
    assert not notes and result["outstanding"]


def test_other_failed_check_blocks_advice_after_pass(monkeypatch):
    notes, result = session(monkeypatch, ["edit", UNIT, PYTEST], task="Run pytest.",
                            override={"exit": 1, "output": "FAILED (failures=1)"})
    assert not notes and result["outstanding"]
