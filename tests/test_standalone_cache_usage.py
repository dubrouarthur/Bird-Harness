"""Offline Chat Completions telemetry. No model or worker is contacted."""

import copy

import pytest

from birds import standalone as runner


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        ({}, None),
        ({"cached_tokens": 0}, 0),
        ({"cached_tokens": 27}, 27),
        ({"prompt_tokens_details": {"cached_tokens": 0}}, 0),
        ({"prompt_tokens_details": {"cached_tokens": 70}}, 70),
        ({"prompt_tokens_details": {"cached_tokens": 71}}, None),
        ({"prompt_tokens_details": {"cached_tokens": -2}}, None),
        ({"prompt_tokens_details": {"cached_tokens": True}}, None),
        ({"prompt_tokens_details": {"cached_tokens": [1]}}, None),
        ({"prompt_tokens_details": {"cached_tokens": "9"}}, None),
        ({"prompt_tokens_details": None}, None),
        ({"prompt_tokens_details": []}, None),
        ({"cached_tokens": False}, None),
        ({"cached_tokens": 7.0}, None),
        ({"cached_tokens": -1}, None),
        ({"cached_tokens": 71}, None),
        ({"cached_tokens": 9, "prompt_tokens_details": {"cached_tokens": 9}}, 9),
        ({"cached_tokens": 9, "prompt_tokens_details": {"cached_tokens": 0}}, None),
        ({"cached_tokens": 0, "prompt_tokens_details": {"cached_tokens": 12}}, None),
        ({"cached_tokens": 0, "prompt_tokens_details": {"cached_tokens": "12"}}, 0),
        ({"cached_tokens": None, "prompt_tokens_details": {"cached_tokens": 8}}, 8),
        ({"prompt_tokens": 0, "cached_tokens": 0}, 0),
        ({"prompt_tokens": None, "cached_tokens": 0}, None),
        ({"prompt_tokens": True, "cached_tokens": 1}, None),
        ({"prompt_tokens": -1, "cached_tokens": 0}, None),
    ],
)
def test_one_consistent_cache_count(extra, expected):
    usage = {"prompt_tokens": 70, "completion_tokens": 6, **extra}
    original = copy.deepcopy(usage)
    actual = runner._completion_usage(usage)
    assert usage == original
    assert {k: v for k, v in actual.items() if k != "cached_tokens"} == {
        k: v for k, v in original.items() if k != "cached_tokens"
    }
    if expected is None:
        assert "cached_tokens" not in actual
    else:
        assert (
            type(actual["cached_tokens"]) is int and actual["cached_tokens"] == expected
        )


def test_usage_optional_and_legacy_counts_without_prompt_total():
    for value in (None, "bad", [42], False, {}):
        assert runner._completion_usage(value) == {}
    assert runner._completion_usage({"cached_tokens": 2}) == {"cached_tokens": 2}
    assert (
        runner._completion_usage({"prompt_tokens_details": {"cached_tokens": 2}})[
            "cached_tokens"
        ]
        == 2
    )


def test_accounting_does_not_change_messages_or_tool_actions(monkeypatch):
    def rpc(self, kind, args):
        assert kind in ("head", "project_read")
        return {"head": "fixture", "output": "Total lines: 1\n1: hello\n"}

    monkeypatch.setattr(runner.Project, "rpc", rpc)

    def simulate(details):
        requests = []

        def send(payload, timeout):
            requests.append(copy.deepcopy(payload))
            assert len(requests) <= 2
            if len(requests) == 1:
                call = {
                    "id": "test",
                    "function": {
                        "name": "project_read",
                        "arguments": {"path": "readme"},
                    },
                }
                choice = {
                    "message": {"tool_calls": [call]},
                    "finish_reason": "tool_calls",
                }
            else:
                choice = {"message": {"content": "Ready."}, "finish_reason": "stop"}
            return {
                "choices": [choice],
                "usage": {
                    "prompt_tokens": 640,
                    "completion_tokens": 17,
                    **details[len(requests) - 1],
                },
            }

        result = runner.session(
            "Read readme.", model="fixture", effort="high", prefix=[], transport=send
        )
        assert len(requests) == 2 and result["calls"] == 1
        assert result["stop"] == "answer" and result["answer"] == "Ready."
        return requests, [
            {k: v for k, v in row.items() if k != "seconds"} for row in result["usage"]
        ]

    reference, plain = simulate([{}, {}])
    requests, counted = simulate(
        [
            {"prompt_tokens_details": {"cached_tokens": 128, "other": "ignore"}},
            {"prompt_tokens_details": {"cached_tokens": 0}},
        ]
    )
    assert requests == reference
    assert all("cached_tokens" not in row for row in plain)
    assert counted == [
        {**plain[0], "cached_tokens": 128},
        {**plain[1], "cached_tokens": 0},
    ]
    requests, ambiguous = simulate(
        [
            {"cached_tokens": 12, "prompt_tokens_details": {"cached_tokens": 7}},
            {"prompt_tokens_details": {"cached_tokens": 1000}},
        ]
    )
    assert requests == reference and ambiguous == plain
