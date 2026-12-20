"""CLI and shared loop must agree during a constrained file-read repair."""

import pytest
from jsonschema import Draft202012Validator
from birds import standalone as runner
from test_read_retry import call, run, READ, WRITE, EXEC, BAD


def read(**kw):
    return call("project_read", path="fixture", **kw)


def tool(payload):
    return next(
        t["function"]["parameters"]
        for t in payload["tools"]
        if t["function"]["name"] == "project_read"
    )


RANGE = read(start=1, to_line=10)
ZERO = read(start=0, to_line=10)


@pytest.mark.parametrize(
    "args",
    [
        {"path": "fixture", "start": 0, "to_line": 10},
        {"path": "fixture", "start": -1},
        {"path": ""},
        {"path": "fixture", "to_line": 0},
    ],
)
def test_exposed_schema_no_longer_invites_invalid_reads(monkeypatch, args):
    _, prompts, _ = run(monkeypatch, [[READ]], git=True)
    spec = tool(prompts[0])
    validator = Draft202012Validator(spec)
    assert validator.is_valid(RANGE["function"]["arguments"])
    assert not validator.is_valid(args)
    bad = call("project_read", **args)
    result = runner.decode_response(
        {
            "choices": [
                {"finish_reason": "tool_calls", "message": {"tool_calls": [bad]}}
            ]
        },
        native=True,
        repo_tools=True,
        diagnostics=True,
    )
    assert result[2]["batch_issue"]["kind"] == "read_cli"


@pytest.mark.parametrize("raw", [ZERO, BAD])
def test_repair_does_not_dispatch_the_out_of_contract_range(monkeypatch, raw):
    actions, prompts, result = run(
        monkeypatch, [[raw], [raw], [RANGE], [READ]], git=True
    )
    assert actions == [("project_read", {"path": "fixture"})]
    assert len(prompts) >= 5
    for p in prompts[2:4]:
        assert len(p["tools"]) == 1
        assert set(tool(p)["properties"]) == {"path"}
    assert "to_line" in prompts[3]["messages"][-1]["content"]
    assert len(prompts[4]["tools"]) > 1
    assert result["work_counters"]["read_schema_retry"] == 1


@pytest.mark.parametrize(
    "batch", [[EXEC], [WRITE], [RANGE, EXEC], [RANGE, WRITE], [READ, READ]]
)
def test_never_retry_non_read_or_batch_in_restricted_turn(monkeypatch, batch):
    actions, prompts, result = run(
        monkeypatch, [[ZERO], [ZERO], batch, [READ]], git=True
    )
    assert not actions and len(prompts) == 3
    assert result["work_counters"]["stop_restricted_read"] == 1


def test_recovery_exhaustion_is_distinct_from_empty_generation(monkeypatch):
    actions, prompts, result = run(
        monkeypatch, [[ZERO]] * 2 + [[RANGE]] * 2 + [[READ]], git=True
    )
    assert not actions and len(prompts) == 4
    assert result["work_counters"]["stop_restricted_read"] == 1
    assert result["work_counters"]["read_schema_retry"] == 1


def test_rejected_format_not_provider_empty(monkeypatch):
    actions, prompts, result = run(monkeypatch, [[BAD]] * 5, git=True)
    assert not actions and result["work_counters"]["stop_invalid_read"] == 1
    assert len(prompts) <= 4


def test_step_budget_applies_in_recovery(monkeypatch):
    actions, prompts, result = run(
        monkeypatch, [[ZERO], [ZERO], [RANGE], [READ]], git=True, cap=3
    )
    assert not actions and result["stop"] == "budget"
    assert len(prompts) == 4 and all(p.get("tools") for p in prompts[:3])
    assert not prompts[-1].get("tools")  # budget summary only


@pytest.mark.parametrize(
    "body,expected",
    [
        (None, True),
        ("", True),
        ([], True),
        ([{"type": "text", "text": ""}], True),
        (["", {"type": "output_text", "text": ""}], True),
        ("irrelevant", False),
        ([{"type": "text", "text": "not empty"}], False),
        ([{"type": "image_url"}], False),
    ],
)
def test_read_retry_candidates_require_empty_text(body, expected):
    data = {
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {"content": body, "tool_calls": [ZERO]},
            }
        ]
    }
    meta = runner.decode_response(data, diagnostics=True, native=True, repo_tools=True)[
        2
    ]
    assert bool(meta["batch_issue"].get("single_read")) is expected


def test_rejected_non_read_never_identified_as_single_read():
    data = {
        "choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": [EXEC]}}]
    }
    meta = runner.decode_response(data, diagnostics=True, read_only=True)[2]
    assert not meta["batch_issue"].get("single_read")
