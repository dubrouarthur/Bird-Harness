"""Both hosts must see the same typed arguments and evidence on the current revision."""
from __future__ import annotations

import json
from threading import Event
from types import SimpleNamespace

import pytest

from birds.harness import controller
from birds.harness.chatroute import call_text
from birds.harness.h166.decision import (
    NativeCalls,
    project_proof,
    review_changed_revision,
)


@pytest.mark.parametrize("value", ['{"value": false}\n', "null", "true", "3.10", '"abc"', "[]", "123", "  0\n",
                                   "\n  keep spaces\n", "</parameter>\n<tool_call>", "é", ""])
def test_file_data_survives_both_envelopes(value):
    args = {"path": "123", "content": value}
    cycle = controller.ACTIVE.cycle()
    for quote in (True, False):
        out = {"text": call_text("project_write", json.dumps(args), quote_strings=quote)}
        step = cycle.decode(out, False, 2)
        assert not step.broken and not step.parse_error
        assert step.parsed["tool_calls"] == [{"name": "project_write", "arguments": args}]
    assert cycle.decisions == 2


@pytest.mark.parametrize("name,args", [
    ("project_run", {"command": "true", "directory": "42", "timeout_s": 9}),
    ("project_read", {"path": "false", "from_line": 1}),
    ("project_edit", {"path": "null", "edits": [{"old": "0", "new": "false"}]}),
])
def test_command_and_path_stay_strings(name, args):
    step = controller.ACTIVE.cycle().decode({"text": call_text(name, args)}, False, 3)
    assert step.parsed["tool_calls"] == [{"name": name, "arguments": args}]


@pytest.mark.parametrize("conflict", [
    {"text": "ok"}, {"finish_reason": "length"}, {"incomplete_tool_batch": True},
    {"cut_call": {"name": "project_run"}}, {"native_transport": False}, {"literal_tool_example": True},
])
def test_native_decision_never_splices_conflicting_data(conflict):
    tools = NativeCalls(({"name": "project_run", "arguments": {"command": "true"}},))
    result = controller.ACTIVE.cycle().decode(
        {"native_transport": True, "validated_calls": tools, **conflict}, False, 3)
    assert result.broken and not result.parsed["tool_calls"]


def test_generation_budget_restored_on_timeout_and_cancel():
    cfg = SimpleNamespace(max_tokens=99)
    seen = []

    def fail(prompt, think, deadline, **kwargs):
        seen.append((cfg.max_tokens, deadline, kwargs["recovering"]))
        raise TimeoutError

    cycle = controller.ACTIVE.cycle()
    agent = SimpleNamespace(cfg=cfg, _generate=fail)
    opts = dict(deadline=100, cap=33, recovering=True, quiet=True)
    with pytest.raises(TimeoutError):
        cycle.project_request(agent, "", False, **opts)
    assert cfg.max_tokens == 99 and seen == [(33, 100, False)]
    cycle.cancel = Event()
    cycle.cancel.set()
    with pytest.raises(controller.Stopped):
        cycle.project_request(agent, "", False, **opts)
    assert cfg.max_tokens == 99 and len(seen) == 1


def project(status="ok", tested="a"):
    return {"head": "b", "made": ["b"], "check_evidence": {
        "test": {"head": tested, "status": status, "command": "never include this command"}
    }}


def test_final_review_only_after_new_edit_once_across_resume():
    memory = {"last_gate_head": "a"}
    state = project()
    kind, text = review_changed_revision(state, memory, "fr")
    assert kind == "note" and "ancienne version" in text and "command" not in text
    assert review_changed_revision(state, json.loads(json.dumps(memory)), "fr") is None
    assert review_changed_revision(state, {"last_gate_head": "b"}, "en") is None
    assert review_changed_revision(state, {}, "en") is None
    assert review_changed_revision(project(tested="b"), {"last_gate_head": "a"}, "en") is None


def test_current_failure_cannot_be_announced_as_pass():
    proof = project_proof(project("failed", "b"))
    assert proof.failed == 1 and proof.stale == 0
    assert "All tests passed" not in proof.final("en", "Done. All tests passed.")
    assert "Tout est au vert" not in proof.final("fr", "Tout est au vert.")
    assert "first assertion" in proof.final("en", "The first assertion failed.")
    assert project_proof(project(tested="b")).final("en", "All checks passed.") == "All checks passed."


def test_new_success_does_not_certify_an_old_suite_or_trigger_another_gate():
    mixed = project()
    mixed["check_evidence"]["other"] = {"head": "b", "status": "ok"}
    proof = project_proof(mixed)
    assert proof.unresolved == 1 and proof.passed == 1
    assert review_changed_revision(mixed, {"last_gate_head": "a"}, "fr") is None
    assert "1 passed" in proof.final("en", "All checks passed.")


def test_standalone_transport_cannot_reenter_outside_a_chat():
    invoked = []

    def transport():
        assert controller.current().calls == 1
        with pytest.raises(controller.Unsettled):
            controller.request(invoked.append, "nested")
        with pytest.raises(controller.Unsettled):
            controller.driven(lambda: controller.request(invoked.append, "child"))()

    controller.request(transport)
    assert invoked == []
    with pytest.raises(RuntimeError, match="Missing"):
        controller.current()


def test_visual_child_inherits_stop_and_never_completes_the_parent():
    cancel = Event()
    calls = []

    @controller.driven
    def look():
        return controller.request(calls.append, "look")

    @controller.driven
    def parent():
        cycle = controller.current()
        assert next(cycle.schedule(lambda: False, cancel)) == "model"
        batch = SimpleNamespace(pending={"check_page": True}, invalid=False, open_batch=True)
        cycle.bind(batch)
        look()
        with pytest.raises(controller.Unsettled):
            controller.request(calls.append, "another action")
        cancel.set()
        with pytest.raises(controller.Stopped):
            look()
        assert controller.current() is cycle and batch.open_batch and batch.pending
        assert cycle.calls == 0

    parent()
    assert calls == ["look"]


@pytest.mark.parametrize("work,expected", [
    ({"open_checks": 1, "failed_here": 1}, "error"),
    ({"open_checks": 1, "failed_here": 0}, "incomplete"),
    ({"open_checks": 0}, "returned"),
])
def test_review_survives_the_host_operation(work, expected):
    def workflow():
        controller.request(lambda private_input: None, "private_input")
        return SimpleNamespace(report={"work": work}, stop_reason="answer")

    result = controller.invoke(None, "canvas", workflow)
    counts = result.report["controller"]
    assert counts["direct_requests"] == 1 and counts[expected] == 1
    assert "private_input" not in repr(counts)


def test_no_generation_under_stopped_operation():
    signal = Event()
    signal.set()
    agent = SimpleNamespace(hooks=SimpleNamespace(cancel=signal))

    def workflow():
        controller.request(lambda: pytest.fail("unexpected model request"))

    with pytest.raises(controller.Stopped):
        controller.invoke(agent, "office", workflow)
