"""The predictor cannot add an action, a retry, an authority, a verdict or user-controlled text."""

import json
import pytest
from birds import standalone
from birds.canvas import recovery_graph as graph
from birds.standalone_trace import DecisionLog

TASK = (
    "Fix the boundary in lib.py. Keep existing tests intact. "
    "Run python3 -m unittest -q and commit on the current branch. Do not push."
)


def simulate(monkeypatch, classifier, *, task=TASK, recording=True, external=True):
    history, prompts, reads = [], [], []

    def router(prefix):
        history.append(prefix)
        return classifier(prefix)

    def rpc(self, name, args):
        if name == "head":
            return {"head": "r0"}
        if name == "git_receipt":
            return dict(
                head="r0", status="clean", oid="a" * 40, branch="main", changed=False
            )
        assert name == "project_read"
        reads.append(args["path"])
        return dict(head="r0", output="Total lines: 1\n1: private_data = 1\n")

    def send(payload, timeout):
        prompts.append(payload["messages"][-1].get("content", ""))
        if len(prompts) == 1:
            calls = [
                {
                    "id": f"call_{i}",
                    "type": "function",
                    "function": {"name": "project_read", "arguments": {"path": path}},
                }
                for i, path in enumerate(("lib.py", "test_lib.py"))
            ]
            return {
                "choices": [
                    {"finish_reason": "tool_calls", "message": {"tool_calls": calls}}
                ]
            }
        return {"choices": [{"finish_reason": "length", "message": {"content": ""}}]}

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session(
        task,
        model="fixture",
        effort="default",
        prefix=["fake"],
        external_limits=external,
        transport=send,
        record_decisions=recording,
        hybrid_router=router if classifier else None,
    )
    assert sorted(reads) == ["lib.py", "test_lib.py"]
    assert result["stop"] == "empty_output" and len(prompts) == 3
    assert ("decision_log" in result) == recording
    log = result.get("decision_log", {})
    assert "private_data" not in json.dumps(log)
    assert "untrusted_label" not in json.dumps([log, prompts])
    return (
        history,
        prompts,
        [row for row in log.get("events", []) if row["event"] == "graph"],
    )


def test_opt_in_and_interrupted(monkeypatch):
    hist, prompts, events = simulate(monkeypatch, lambda h: ("run", "edit", "edit"))
    assert hist == [("rr",), ("rr",)]
    assert graph._SLICE in prompts[1] and graph._REPRODUCE in prompts[2]
    assert [(e["request"], e["reason"], e["delivered"]) for e in events] == [
        (2, "slice", True),
        (3, "reproduce", True),
    ]
    assert all(e["hybrid"] == "edit" for e in events)
    _, hidden, _ = simulate(
        monkeypatch, lambda h: ("run", "edit", "edit"), recording=False
    )
    assert hidden == prompts
    _, plain, events = simulate(monkeypatch, None)
    assert not events and graph._SLICE not in plain[1] and graph._REPRODUCE in plain[2]


@pytest.mark.parametrize(
    "classifier",
    [
        lambda _: ("edit", "edit", "other"),
        lambda _: ("edit", "edit", "read"),
        lambda _: ("edit", "edit", "untrusted_label"),
        lambda _: ("edit",),
        lambda _: 1 / 0,
    ],
)
def test_abstain_without_disabling_existing_recovery(monkeypatch, classifier):
    _, prompts, events = simulate(monkeypatch, classifier)
    assert graph._SLICE not in prompts[1] and graph._REPRODUCE in prompts[2]
    assert [row["delivered"] for row in events] == [False, True]


def test_restricted(monkeypatch):
    for options in (
        {"external": False},
        {"task": "Fix the boundary in lib.py. Do not run tests. Commit it."},
    ):
        hist, prompts, events = simulate(
            monkeypatch, lambda h: ("edit",) * 3, **options
        )
        assert not hist and not events
        assert graph._SLICE not in prompts[1] and graph._REPRODUCE not in prompts[2]


def test_pending_message_cannot_be_counted_twice_or_when_removed():
    log = DecisionLog()
    log.plan_graph("slice", graph._SLICE, ())
    log.begin(1, False, False)
    log.observe_prompt([{"role": "tool", "content": graph._SLICE}])
    log.observe_prompt([{"role": "user", "content": graph._SLICE}])
    assert [e["delivered"] for e in log.events if e["event"] == "graph"] == [False]
    log.rejected("mixed_actions")
    log.begin(2, False, False)
    assert log.encode() == ("f", "-")
    assert log.encode(interrupted=True) == ("f",)
    log.dropped = 1
    assert not log.encode()
