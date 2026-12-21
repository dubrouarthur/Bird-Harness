import json
from copy import deepcopy

import pytest

from birds.harness.native_terminal import _observation, run


def call(i=1, name="terminal", raw='{"command":"pwd"}'):
    return {"id": str(i), "type": "function", "function": {"name": name, "arguments": raw}}


def reply(*actions, reason="tool_calls"):
    return {"finish_reason": reason, "message": {"role": "assistant", "content": "check",
            "reasoning": "provider-only", "tool_calls": list(actions)}}


DONE = reply(call(9, "finish", "{}"))


def replay(*sequence, results=None, **kwargs):
    turns = iter(sequence)
    snapshots, commands = [], []
    outputs = iter(results) if results else None

    def send(msg, tools):
        assert [x["function"]["name"] for x in tools] == ["terminal", "finish"]
        snapshots.append(deepcopy(msg))
        return next(turns)

    def perform(cmd, timeout):
        commands.append(cmd)
        assert 0 < timeout <= 30
        return next(outputs) if outputs else {"returncode": 0, "output": "src"}

    summary = run("Check the tree", query=send, execute=perform, **kwargs)
    assert "provider-only" not in str(summary)
    return snapshots, commands, summary


@pytest.mark.parametrize("item", [
    reply(call(), call()), reply(call(), call(2, "finish", "{}")),
    reply(call(), call(2, "other")), reply(call(), reason="length"),
    reply(call(), call(2, raw='{"command":"pwd","command":"ls"}')),
    reply(call(raw='{"command":"x","extra":1}')), reply(call(raw='{"command":1}')),
    reply(call(raw='{"command":"\\udc85"}')), reply(call(raw='{bad')), reply(),
    reply(call(raw="null")), reply(call(raw="[]")), reply(call(raw='{"command":""}')),
    {"finish_reason": "stop", "message": {"content": "run pwd then finish"}},
])
def test_bad_calls_never_execute_a_prefix(item):
    seen, commands, summary = replay(item, DONE)
    assert not commands and summary["calls"] == 2
    assert "No command ran" in seen[-1][-1]["content"]


@pytest.mark.parametrize("field", [None, "reasoning", "reasoning_content"])
def test_scoped_extension_and_serial_groups(field):
    seen, commands, result = replay(reply(call(), call(2, raw='{"command":"ls"}')),
                                    DONE, continuation=field)
    assert commands == ["pwd", "ls"]
    assert [row["tool_call_id"] for row in seen[-1][-2:]] == ["1", "2"]
    assert seen[-1][-3]["content"] == "check"
    assert ("provider-only" in str(seen)) == (field == "reasoning")
    assert result["runs"] == 2 and result["calls"] == 2 and result["stop"] == "answer"
    assert "provider-only" not in str(replay(DONE, continuation=field))


def test_deadline_and_receipts():
    with pytest.raises(ValueError):
        replay(reply(call()), results=[{}])
    row = json.loads(_observation({"output": "ok", "returncode": 0, "timed_out": True}))
    assert row["timed_out"] and row["status"] == "incomplete"
    row = json.loads(_observation({"output": "a" * 8000 + "\nFAILED item\n" + "b" * 10000, "returncode": 2}))
    assert row["diagnostics"] == ["FAILED item"] and row["omitted"] > 0
    assert replay(reply(call()), max_steps=1)[2]["stop"] == "budget"
    assert replay(reply(), reply(), reply())[2]["stop"] == "stuck"


def test_repetition_uses_full_receipt_and_revision():
    inputs = [reply(call(i)) for i in range(6)]
    assert replay(*inputs, DONE)[2]["repeated"] == 1
    outputs = [{"output": "x" * 9000 + str(n) + "y" * 9000, "returncode": 0} for n in range(6)]
    assert not replay(*inputs, DONE, results=outputs)[2].get("repeated")
    outputs = [{"output": "", "returncode": 0, "revision": n} for n in range(6)]
    assert not replay(*inputs, DONE, results=outputs)[2].get("repeated")


def test_history_never_orphans_results():
    receipts = [{"output": "z" * 1000, "returncode": 0}] * 8
    seen, commands, _summary = replay(*(reply(call(i)) for i in range(8)), DONE, results=receipts,
                                       continuation="reasoning", window_chars=4096)
    assert len(commands) == 8 and 4 <= len(seen[-1]) < 12
    for request in seen:
        expected = [c["id"] for m in request for c in m.get("tool_calls", [])]
        assert [m["tool_call_id"] for m in request if m["role"] == "tool"] == expected
        assert request[0]["role"] == "system" and request[1]["content"] == "Check the tree"


def test_delivery_review_is_once_and_never_grants_a_verdict():
    seen, commands, summary = replay(DONE, DONE, audit=lambda: True)
    assert not commands and summary["review"] == 1 and summary["calls"] == 2
    assert "delivery" in seen[1][-1]["content"]
    assert "success" not in summary and "reward" not in summary
