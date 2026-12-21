"""Scripted sessions. Compare the exact requests, observed actions and controller choices."""

import json
from types import SimpleNamespace

import pytest

from birds import standalone as cli
from birds.standalone_trace import DecisionLog


def exercise(monkeypatch, *, enabled=False, trajectory=None):
    requests, executed = [], []
    sequence = [
        ("project_read", {}),
        ("project_run", {"command": "python3 secret.py"}),
        ("project_write", {"path": "secret.py", "content": "secret-value"}),
        *[("project_run", {"command": "cat secret.py"})] * 4,
    ]

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "secret-before"}
        executed.append(kind)
        if kind == "project_write":
            return {"head": "secret-after", "output": "secret-saved"}
        assert kind == "project_run"
        return {
            "head": self.state["head"],
            "output": "secret-results",
            "timed_out": False,
            "exit": int(args["command"].startswith("python")),
        }

    def send(data, timeout):
        i = len(requests)
        requests.append(json.dumps(data))
        assert i < 12
        if i >= len(sequence) or not data.get("tools"):
            return {
                "choices": [
                    {"finish_reason": "stop", "message": {"content": "secret-answer"}}
                ]
            }
        name, args = sequence[i]
        call = {
            "id": "secret-call",
            "type": "function",
            "function": {"name": name, "arguments": args},
        }
        return {
            "choices": [
                {
                    "finish_reason": "tool_calls",
                    "message": {
                        "tool_calls": [call],
                        "reasoning_content": "secret-thought",
                    },
                }
            ]
        }

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    result = cli.session(
        "Inspect secret.py and change it.",
        model="secret-model",
        effort="high",
        prefix=[],
        transport=send,
        external_limits=True,
        trajectory=trajectory,
        record_decisions=enabled,
    )
    return requests, executed, result


@pytest.mark.parametrize("atif", [True, False])
def test_diagnostics_never_change_decisions(monkeypatch, tmp_path, atif):
    plain, executed, original = exercise(
        monkeypatch, trajectory=tmp_path / "off.json" if atif else None
    )
    path = tmp_path / "on.json" if atif else None
    recorded, observed, result = exercise(monkeypatch, enabled=True, trajectory=path)
    assert "decision_log" not in original
    assert plain == recorded and observed == executed
    if atif:
        on = json.loads(path.read_text())
        off = json.loads((tmp_path / "off.json").read_text())
        assert "decision_log" not in path.read_text()
        assert on["steps"] == off["steps"] and on["extra"] == off["extra"]
    log = result.pop("decision_log")
    for k in (
        "calls",
        "provider_requests",
        "stop",
        "work_counters",
        "answer",
        "outstanding",
    ):
        assert original[k] == result[k]
    assert log["requests"] == len(plain) and log["dropped"] == 0
    assert "secret" not in json.dumps(log)
    events = log["events"]
    assert events[1] == {"request": 1, "event": "rejected", "reason": "schema"}
    actions = [e for e in events if e["event"] == "action"]
    assert [e["tool"] for e in actions] == executed
    assert actions[0]["outcome"] == "nonzero"
    assert actions[1]["revision"] == "changed"
    assert actions[2]["outcome"] == "exit_zero"
    refused = [e for e in events if e["event"] == "refused"]
    assert len(refused) == result["work_counters"]["runs_refused"] > 0
    assert all(e["reason"] == "refused_repeat" for e in refused)
    assert log["stop"] == result["stop"]


def test_limits_and_unknowns(monkeypatch):
    log = DecisionLog()
    monkeypatch.setattr(log, "LIMIT", 4)
    log.begin(1, False, True)
    log.refused("secret")
    log.rejected("secret")
    log.action(
        SimpleNamespace(tool="secret", error="secret", decision="allow"),
        "secret",
        {},
        None,
    )
    log.begin(2, True, True)
    log.recovery(True)
    report = log.report("secret", "secret")
    assert (
        report["dropped"] == 2
        and len(report["events"]) == 4
        and report["requests"] == 2
    )
    assert report["events"][0]["mode"] == "single_repair"
    assert "secret" not in json.dumps(report)


@pytest.mark.parametrize(
    "state,outcome",
    [
        ({"timed_out": True}, "timeout"),
        ({"suite_issue": "coverage"}, "coverage"),
        ({"unverified": True}, "uncertain"),
        ({"changed_during_run": True}, "uncertain"),
        ({"omitted": True}, "uncertain"),
        ({"complete": False}, "uncertain"),
        ({"exit": False}, "uncertain"),
        ({"exit": 2}, "nonzero"),
    ],
)
def test_stale_receipts_never_count(state, outcome):
    run = SimpleNamespace(tool="project_run", error=None, decision="allow")
    receipt = {"complete": True, "exit": 0, **state}
    assert DecisionLog._outcome(run, receipt, None) == outcome
    assert DecisionLog._outcome(run, receipt, receipt) == "no_receipt"
