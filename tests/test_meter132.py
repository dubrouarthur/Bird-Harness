"""Local provider contract. A clipped legacy proposal never authorizes an action."""
import itertools

import pytest

from birds import standalone as runner


def response(end, **fields):
    return {"choices": [{"finish_reason": end, "message": {"role": "assistant", **fields}}]}


@pytest.mark.parametrize("reason,fields", list(itertools.product(
    ["length", "max_tokens", "max_output_tokens"],
    [{}, {"tool_calls": None}, {"tool_calls": []}],
)))
def test_cut_legacy_call_has_no_modern_tail(reason, fields):
    old = {"name": "project_read", "arguments": '{"path":'}
    reply = response(reason, function_call=old, **fields)
    assert runner.decode_response(reply) == ("", "length", {"cut_call": {"name": ""}})


@pytest.mark.parametrize("fields", [
    {"function_call": {"name": "untrusted", "arguments": "discard me"}},
    {"function_call": True, "tool_calls": []},
    {"function_call": False, "tool_calls": []},
])
def test_cut_session_returns_to_model_without_running_a_command(monkeypatch, fields):
    actions, requests = [], []

    def rpc(self, kind, args):
        actions.append(kind)
        return {"head": "fixed"}

    def send(payload, timeout):
        requests.append(payload)
        if len(requests) == 1:
            return response("length", **fields)
        assert len(requests) == 2 and "discard me" not in str(payload)
        return response("stop", content="Recovered.")

    monkeypatch.setattr(runner.Project, "rpc", rpc)
    out = runner.session("Check this project.", model="fixture", effort="high", prefix=["unused"],
                         external_limits=True, transport=send)
    assert actions == ["head"] and out["calls"] == 0
    assert len(requests) == 2 and out["answer"] == "Recovered."


@pytest.mark.parametrize("bad", [True, -1, 0.1, "3", {}, []])
def test_external_counts_must_be_nonnegative_integers(bad):
    assert runner._controller_usage({"prompt_tokens": bad, "cached_tokens": 0, "completion_tokens": bad}) == {}


@pytest.mark.parametrize("n", [0, 100])
def test_meter_projection_preserves_reported_zero_and_never_promotes_metadata(n):
    usage = {"prompt_tokens": 100, "completion_tokens": 17,
             "prompt_tokens_details": {"cached_tokens": n, "other": "ignore"},
             "model": "private", "cut_call": {}, "never": []}
    assert runner._controller_usage(usage) == {
        "prompt_tokens": 100, "completion_tokens": 17, "cached_tokens": n,
    }


def test_unknown_and_conflicting_cache_are_not_zero():
    assert runner._controller_usage(None) == {}
    assert runner._controller_usage({"prompt_tokens": 100}) == {"prompt_tokens": 100}
    assert runner._controller_usage({"cached_tokens": 0, "prompt_tokens_details": {"cached_tokens": 10}}) == {}


def test_unknown_usage_keys_cannot_replace_the_decoded_answer(monkeypatch):
    def send(payload, timeout):
        reply = response("stop", content="Completed.")
        reply["usage"] = {"prompt_tokens": 640, "completion_tokens": 12, "cached_tokens": 0,
                          "finish_reason": "length", "cut_call": {"name": "not-an-action"},
                          "usage_data": "never include this"}
        return reply

    monkeypatch.setattr(runner.Project, "rpc", lambda *args: {"head": "fixed"})
    out = runner.session("Check this project.", model="fixture", effort="high", prefix=["unused"],
                         external_limits=True, transport=send)
    assert out["provider_requests"] == 1 and out["calls"] == 0
    assert out["answer"] == "Completed." and "never include this" not in repr(out)
    assert out["usage"][0]["cached_tokens"] == 0
