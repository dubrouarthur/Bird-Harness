"""No real network, model, credentials or benchmark task."""
import json

import pytest

from birds.harness.terminal_chat import ChatRoute, Usage, solve_matched


HOST = dict(system="Linux", release="6", version="fixture", machine="x86_64")
SUBMIT = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"


def ok(cmd=SUBMIT):
    tool = dict(type="function", id="a", function=dict(name="bash", arguments=json.dumps({"command": cmd})))
    return dict(finish_reason="tool_calls", message=dict(role="assistant", tool_calls=[tool]))


def reply(choice, model="demo", **usage):
    return dict(model=model, choices=[choice], usage=dict(prompt_tokens=5, completion_tokens=7, **usage))


def run(answers, seen, actions, *, output=None):
    def send(body, left):
        assert 0 < left <= 90
        seen.append(body)
        return answers[len(seen) - 1]

    def execute(command, limit):
        actions.append(command)
        return dict(returncode=0, output=command[5:] + "\n")

    return solve_matched("Use this sandbox.", send=send, execute=execute, max_steps=len(answers),
                         route=ChatRoute("demo:route", output), sandbox_platform=HOST,
                         window_chars=24000, seconds=90, timeout_guidance=True)


def test_no_implicit_output_ceiling_on_first_or_later_turns():
    seen, actions = [], []
    first = ok("echo 1")
    first["message"].update(content=None, extra={"private": 1})
    second = ok("echo 2")
    second["message"].update(content="", reasoning_content="synthetic")
    result = run([reply(first), reply(second), reply(ok())], seen, actions)
    assert result["stop"] == "answer"
    assert actions == ["echo 1", "echo 2", SUBMIT]
    for row in seen:
        assert set(row) == {"model", "tools", "reasoning_effort", "messages"}
        assert row["model"] == "demo:route" and row["reasoning_effort"] == "high"
    m, n = [m for m in seen[-1]["messages"] if m["role"] == "assistant"]
    assert "content" not in m and "extra" not in m
    assert n["content"] == "" and n["reasoning_content"] == "synthetic"
    assert m["provider_specific_fields"] == {"refusal": None}
    assert "synthetic" not in repr(result)


@pytest.mark.parametrize("key", ["max_tokens", "max_completion_tokens", "max_output_tokens",
                                 "temperature", "top_p", "stop"])
def test_proxy_settings_cannot_quietly_diverge(key):
    route = ChatRoute("demo:route")
    data = dict(model="demo", tools=[{}], messages=[{}], reasoning_effort="high")
    with pytest.raises(ValueError):
        route.project(dict(data, **{key: 32768}), alias="demo")
    with pytest.raises(ValueError):
        route.project(data, alias="other")


def test_explicit_allowance_and_provider_validation():
    seen, actions = [], []
    run([reply(ok())], seen, actions, output=17000)
    assert seen[0]["max_tokens"] == 17000
    for bad in [reply(ok(), model="other"), {"choices": [ok()]},
                {"model": "demo", "choices": [], "usage": dict(prompt_tokens=1, completion_tokens=1)}]:
        actions = []
        with pytest.raises(ValueError):
            run([bad], [], actions)
        assert not actions
    for n in (False, 0, -1, 0.1):
        with pytest.raises(ValueError):
            ChatRoute("model", n)


@pytest.mark.parametrize("reason", ["length", "max_tokens", "max_output_tokens", "tool_calls", "stop"])
def test_missing_action_never_replayed_or_counted_as_success(reason):
    actions, seen = [], []
    missing = dict(finish_reason=reason, message=dict(role="assistant", content=None))
    result = run([reply(missing), reply(ok())], seen, actions)
    assert result["calls"] == 2 and result["empty_reply"] == 1
    assert result.get("cuts", 0) == int(reason not in ("stop", "tool_calls"))
    assert result.get("missing_tool_batch", 0) == int(reason == "tool_calls")
    assert result["usage_blocks"][0]["output"] == 14 and actions == [SUBMIT]
    assert seen[1]["messages"][-1]["role"] == "user"


def test_invalid_batch_cannot_execute_an_earlier_sibling():
    actions = []
    bad = ok("echo 42")
    bad["message"]["tool_calls"].append({"type": "function", "id": "missing"})
    result = run([reply(bad), reply(ok())], [], actions)
    assert result["invalid_batch"] == 1 and actions == [SUBMIT]


def test_intervals_separate_unknown_from_observed_zero():
    meter = Usage()
    for _ in range(20):
        meter.add(reply(ok(), completion_tokens_details={"reasoning_tokens": 0}))
    meter.add(reply(ok()))
    assert [b["first"] for b in meter.blocks] == [1, 21]
    assert [b["output"] for b in meter.blocks] == [140, 7]
    assert [b["detailed_calls"] for b in meter.blocks] == [20, 0]
    assert [b["longest"] for b in meter.blocks] == [7, 7]
