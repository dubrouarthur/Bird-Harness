"""Differential checks use generated tool responses, never a model or network."""
import json

import pytest

from birds.harness.terminal_agent import solve
from birds.harness.terminal_history import size
from birds.harness.terminal_reference import linux_request

PLATFORM = dict(system="Linux", release="6.1", version="fixture", machine="x86_64")
END = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"


def action(*commands):
    calls = [
        {"id": f"k{n}", "type": "function",
         "function": {"name": "bash", "arguments": json.dumps({"command": c})}}
        for n, c in enumerate(commands)
    ]
    return {"finish_reason": "tool_calls", "message": {"role": "assistant", "tool_calls": calls}}


def drive(commands, results, *, enabled=True, window=140000):
    observed, executed = [], []
    turns = iter([*commands, (END,)])
    results = iter(results)

    def send(history, tools):
        observed.append(history)
        assert size(history) <= window
        assert tools[0]["function"]["description"] == "Execute a bash command"
        return action(*next(turns))

    def execute(command, timeout):
        assert 0 < timeout <= 30
        if command == END:
            return dict(output=END[5:], returncode=0)
        executed.append(command)
        return next(results)

    report = solve("exercise", query=send, execute=execute, profile="mini-2.4.6",
                   sandbox_platform=PLATFORM, window_chars=window, timeout_guidance=enabled)
    return observed, executed, report


def timeout(n, revision=None):
    return dict(output=f"Test {n}\n", timed_out=True, returncode=124, revision=revision)


def test_same_request_and_evidence_until_an_intervention_is_due():
    turns = [("slow", "never"), ("slow", "never")]
    control, calls, unchanged = drive(turns, [timeout(1), timeout(2)], enabled=False)
    arm, runs, report = drive(turns, [timeout(1), timeout(2)])
    assert calls == runs == ["slow", "slow"]
    assert arm[:2] == control[:2] and arm[2][:-1] == control[2]
    assert report["skipped"] == 2 and report["timeouts"] == 2
    assert report["timeout_hints"] == 1 and not unchanged.get("timeout_hints")
    assert report["calls"] == unchanged["calls"] == 3
    assert not report.get("repeated")
    assert [row["tool_call_id"] for row in arm[2][-3:-1]] == ["k0", "k1"]
    assert json.loads(arm[2][-2]["content"])["executed"] is False
    assert arm[2][-1]["role"] == "user" and "more than once" in arm[2][-1]["content"]


@pytest.mark.parametrize("event", [
    {"returncode": 124, "output": "Timeout"},
    {"returncode": 0, "output": "", "capture_incomplete": True},
    {"returncode": 1, "output": "", "exception_info": "Timeout"},
])
def test_untrusted_or_clipped_output_is_not_a_timeout(event):
    _, _, report = drive([("slow",)] * 4, [event] * 4)
    assert not report.get("timeout_hints") and not report["timeouts"]


def test_new_revision_success_and_expired_identity_do_not_trigger():
    _, _, report = drive([("slow",)] * 4, [timeout(1, "a"), timeout(2, "b"),
                          dict(output="ok", returncode=0, revision="b"), timeout(3, "b")])
    assert not report.get("timeout_hints")
    ok = {"returncode": 0, "output": "read"}
    _, _, report = drive([("slow",)] + [(str(i),) for i in range(8)] + [("slow",)],
                         [timeout(1)] + [ok] * 8 + [timeout(2)])
    assert not report.get("timeout_hints")


def test_separated_retries_and_multiple_slow_commands():
    _, _, report = drive([("slow",), ("read",), ("slow",)],
                         [timeout(1), {"returncode": 0, "output": "ok"}, timeout(2)])
    assert report["timeout_hints"] == 1
    seen, _, report = drive([(str(i),) for i in range(7)], [timeout(i) for i in range(7)])
    assert report["timeout_hints"] == 1 and report["timeouts"] == 7
    assert "Three recent commands" in seen[3][-1]["content"]


def test_minimum_window_preserves_all_ids_and_timeout_even_for_long_changing_logs():
    receipts = [dict(timeout(i), output="a" * 15000 + str(i)) for i in (0, 1)]
    seen, calls, report = drive([("slow", "skip")] * 2, receipts, window=4600)
    assert calls == ["slow", "slow"] and report["timeout_hints"] == 1
    assert json.loads(seen[-1][-3]["content"])["timed_out"] is True
    assert json.loads(seen[-1][-2]["content"])["executed"] is False
    assert len(seen[-1][-1]["content"]) < 300


def test_reference_profile_is_bound_to_runtime_and_keeps_task_literal():
    task = "{{machine}} " + END + "\n{{task}}"
    text, fmt = linux_request(task, PLATFORM)
    assert task in text and "Linux 6.1 fixture x86_64" in text
    assert fmt.submit == END
    fmt.schema.clear()
    assert linux_request(task, PLATFORM)[1].schema["function"]["name"] == "bash"
    for extra in (dict(interpreter="sh"), dict(python_project=True), dict(timeout_guidance=1)):
        with pytest.raises(ValueError):
            solve(task, query=None, execute=None, profile="mini-2.4.6", sandbox_platform=PLATFORM, **extra)
    for invalid in [None, {}, dict(PLATFORM, system="Darwin"), dict(PLATFORM, release="r\nfoo")]:
        with pytest.raises(ValueError):
            linux_request(task, invalid)
