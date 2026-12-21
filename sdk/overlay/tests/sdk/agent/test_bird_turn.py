"""Regression cases for the Bird SDK source fork. No provider or shell."""

import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from litellm.types.utils import ModelResponse

from openhands.sdk import LLM, Agent, Conversation
from openhands.sdk.agent.agent import _ActionBatch
from openhands.sdk.conversation import ConversationState
from openhands.sdk.conversation.state import ConversationExecutionStatus
from openhands.sdk.event import (
    ActionEvent,
    AgentErrorEvent,
    MessageEvent,
    ObservationEvent,
)
from openhands.sdk.llm import LLMResponse, Message, MessageToolCall
from openhands.sdk.llm.utils.metrics import MetricsSnapshot, TokenUsage
from openhands.sdk.tool import Observation
from openhands.sdk.tool.builtins import FinishTool


def call(name, key):
    return MessageToolCall(
        name=name,
        id=key,
        origin="completion",
        arguments='{"message":"ok"}' if name == "finish" else '{"thought":"test"}',
    )


def dispatch(calls, use_async):
    msg = Message(role="assistant", tool_calls=calls)
    response = LLMResponse(
        message=msg,
        metrics=MetricsSnapshot(
            model_name="test",
            accumulated_cost=0,
            max_budget_per_task=0,
            accumulated_token_usage=TokenUsage(model="test"),
        ),
        raw_response=MagicMock(spec=ModelResponse, id="turn1"),
    )
    agent = Agent(
        llm=LLM(model="test-model"),
        tools=[],
        include_default_tools=["FinishTool", "ThinkTool"],
    )
    conv = Conversation(agent=agent)
    try:
        conv._ensure_agent_ready()
        events = []
        args = (msg, response, conv, conv.state, events.append)
        if use_async:
            asyncio.run(agent._ahandle_tool_calls(*args))
        else:
            agent._handle_tool_calls(*args)
        return events, conv.state.execution_status
    finally:
        conv.close()


@pytest.mark.parametrize("asynchronous", [False, True])
def test_finish_barrier(asynchronous):
    events, status = dispatch(
        [call("think", "one"), call("finish", "two"), call("think", "three")],
        asynchronous,
    )
    assert [e.tool_call_id for e in events if isinstance(e, ActionEvent)] == [
        "one",
        "two",
    ]
    assert not ConversationState.get_unmatched_actions(events)
    assert status == ConversationExecutionStatus.FINISHED


@pytest.mark.parametrize("asynchronous", [False, True])
def test_duplicate_ids_no_execution(asynchronous):
    events, status = dispatch(
        [call("think", "same"), call("finish", "same")], asynchronous
    )
    assert not any(isinstance(e, ActionEvent) for e in events)
    assert any(
        isinstance(e, MessageEvent) and e.source == "environment" for e in events
    )
    assert status != ConversationExecutionStatus.FINISHED


@pytest.mark.parametrize("asynchronous", [False, True])
def test_invalid_action_cannot_finish(asynchronous):
    events, status = dispatch(
        [call("no_such_tool", "bad"), call("finish", "two")], asynchronous
    )
    assert not ConversationState.get_unmatched_actions(events)
    assert status != ConversationExecutionStatus.FINISHED


class TestResultObservation(Observation):
    __test__ = False
    exit_code: int | None = 0
    timeout: bool = False


def action(key, name):
    return SimpleNamespace(id=key, tool_call_id="call-" + key, tool_name=name)


def result(a, **fields):
    return ObservationEvent(
        action_id=a.id,
        tool_name=a.tool_name,
        tool_call_id=a.tool_call_id,
        observation=TestResultObservation.from_text(text="value", **fields),
    )


@pytest.mark.parametrize(
    "kind",
    [
        "missing",
        "extra",
        "wrong_call",
        "wrong_action",
        "wrong_tool",
        "double",
        "timeout",
        "failed",
        "cancel",
        "error",
        "blocked",
        "rejected_finish",
        "ok",
    ],
)
def test_accounting_before_finish(kind):
    run, end = action("1", "terminal"), action("2", FinishTool.name)
    fields = {
        "failed": {"exit_code": 1},
        "timeout": {"timeout": True, "exit_code": -1},
        "error": {"is_error": True},
    }.get(kind, {})
    obs = result(run, **fields)
    if kind.startswith("wrong"):
        key = {
            "wrong_call": "tool_call_id",
            "wrong_action": "action_id",
            "wrong_tool": "tool_name",
        }[kind]
        obs = obs.model_copy(update={key: "wrong"})
    results = [[obs], [result(end)]]
    if kind == "missing":
        results.pop()
    elif kind == "extra":
        results.append([obs])
    elif kind == "double":
        results[0].append(obs)
    elif kind == "cancel":
        results[1] = [_ActionBatch._failure(end, "cancelled")]
    blocked = {
        "blocked": {run.id: "policy"},
        "rejected_finish": {end.id: "policy"},
    }.get(kind, {})
    if blocked:
        results.pop(0 if kind == "blocked" else 1)
    batch = _ActionBatch([run, end], True, blocked)
    batch._collect([a for a in [run, end] if a.id not in blocked], results)
    batch.check_results()
    if kind in {"wrong_call", "wrong_tool", "wrong_action", "double", "extra"}:
        assert isinstance(batch.results_by_id[run.id][0], AgentErrorEvent)
    done = []
    batch.finalize(
        lambda event: None, lambda event: (False, None), lambda: done.append(True)
    )
    assert bool(done) == (kind == "ok")


def test_action_ledger_redacts_arguments_and_ids():
    from openhands.sdk.agent.action_ledger import ActionLedger

    events, _ = dispatch(
        [
            call("think", "privateid1"),
            call("think", "privateid2"),
            call("finish", "privateid3"),
        ],
        False,
    )
    rows = []
    ledger = ActionLedger(rows.append)
    for event in events:
        ledger(event)
    ledger.close()
    assert [r["repeat_of"] for r in rows if r["event"] == "action"] == [0, 1, 0]
    assert [r["index"] for r in rows if r["event"] == "result"] == [1, 2, 3]
    assert rows[-1] == {"event": "end", "actions": 3, "unresolved": 0}
    assert "privateid" not in repr(rows)
    assert "test" not in repr(rows)


def test_lost_result_never_claims_success():
    from openhands.sdk.agent.action_ledger import ActionLedger

    events, _ = dispatch([call("finish", "unique")], False)
    rows = []
    ledger = ActionLedger(rows.append)
    for event in events:
        if isinstance(event, ActionEvent):
            ledger(event)
    ledger.close()
    assert rows[-1]["unresolved"] == 1


def test_preexisting_trailing_action_is_resolved_without_reexecution():
    original, _ = dispatch([call("finish", "last")], False)
    followup, _ = dispatch([call("think", "later")], False)
    actions = [e for e in original + followup if isinstance(e, ActionEvent)]
    results = [e for e in original if isinstance(e, ObservationEvent)]
    batch = _ActionBatch(actions[:1], True, {}, {actions[0].id: results})
    conv = MagicMock()
    emitted = []
    agent = Agent(llm=LLM(model="test-model"), tools=[])
    agent._commit_batch(conv, actions, batch, emitted.append)
    assert isinstance(emitted[-1], AgentErrorEvent)
    assert emitted[-1].tool_call_id == "later"
    assert not ConversationState.get_unmatched_actions(actions + emitted)
