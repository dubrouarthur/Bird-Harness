"""Instrument the actual SDK call stack, never a branding field."""
from types import SimpleNamespace

import pytest

from birds.harness import controller
from birds.harness.h166.agent import Agent
from birds.harness.h166.decision import NativeCalls


def test_transport_really_runs_inside_the_sdk_and_honors_its_prepared_messages(monkeypatch):
    stack = []
    step = Agent._step

    def observe(self, *args, **kwargs):
        stack.append("entered")
        try:
            return step(self, *args, **kwargs)
        finally:
            stack.append("returned")

    monkeypatch.setattr(Agent, "_step", observe)
    rows = [{"role": "system", "content": "System"}, {"role": "user", "content": "Hello"},
            {"role": "user", "content": "World"}]
    tools = [{"type": "function", "function": {"name": "project_read"}}]
    offered = {"name": "project_read", "arguments": {"path": "123"}}
    host = SimpleNamespace(cfg=SimpleNamespace(max_calls_per_step=2))

    def provider(messages, schemas):
        assert stack == ["entered"]
        stack.append("sent")
        # SDK projection merges adjacent plain user messages.
        assert [x["content"] for x in messages] == ["System", "Hello\nWorld"]
        assert schemas == tools
        return {"native_transport": True, "validated_calls": NativeCalls((offered,))}, None

    with controller.scope() as cycle:
        _, _, result = cycle.chat_step(host, rows, tools, False, provider)
        assert stack == ["entered", "sent", "returned"]
        assert cycle.driver.steps == 1
        assert result.parsed["tool_calls"] == [offered]
        assert cycle.driver.engine.llm._send is None
        assert not cycle.driver.engine.tools_map and not cycle.driver.engine._proposed
    assert len(rows) == 3


def test_failure_never_goes_around_sdk_or_replays_transport(monkeypatch):
    def interrupted(*a, **k):
        raise RuntimeError("SDK interrupted")

    monkeypatch.setattr(Agent, "_step", interrupted)
    with controller.scope() as cycle, pytest.raises(RuntimeError, match="SDK interrupted"):
        cycle.chat_step(None, [{"role": "user", "content": "test"}], [], False,
                        lambda *_: pytest.fail("uncontrolled provider request"))


def test_transport_error_cannot_leak_to_another_turn_or_send_twice():
    attempts = []
    host = SimpleNamespace(cfg=SimpleNamespace(max_calls_per_step=2))

    def fail(messages, tools):
        attempts.append(1)
        raise TimeoutError

    with controller.scope() as cycle:
        with pytest.raises(TimeoutError):
            cycle.chat_step(host, [{"role": "user", "content": "Check"}], [], False, fail)
        assert attempts == [1] and cycle.driver.steps == 0
        assert cycle.driver.engine.llm._send is None
        assert not cycle.driver.engine.tools_map and not cycle.driver.engine._proposed


def test_bad_proposal_invalidates_the_entire_batch_before_construction():
    host = SimpleNamespace(cfg=SimpleNamespace(max_calls_per_step=2))
    batch = NativeCalls(({"name": "read", "arguments": {}}, {"name": "write", "arguments": ["bad"]}))
    with controller.scope() as cycle:
        _, _, result = cycle.chat_step(host, [{"role": "user", "content": "test"}], [], False,
                                       lambda *_: ({"native_transport": True, "validated_calls": batch}, None))
        assert result.broken and result.parse_error and not result.parsed["tool_calls"]
        assert result.native is None and not cycle.driver.engine._proposed


def test_final_review_has_no_tools_and_cannot_replace_the_project_choice():
    host = SimpleNamespace(cfg=SimpleNamespace(max_calls_per_step=2))
    with controller.scope() as cycle:
        rows = [{"role": "user", "content": "Review"}]
        out, stream = controller.text_step(host, rows, lambda view, tools: ({"text": view[0]["content"]}, tools))
        assert (out, stream) == ({"text": "Review"}, [])
        assert cycle.driver.steps == 1 and cycle._selected is None
