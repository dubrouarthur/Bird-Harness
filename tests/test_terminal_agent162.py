import json
from copy import deepcopy

import pytest

from birds.harness.native_terminal import run
from birds.harness.shell_format import ShellFormat
from birds.harness.terminal_agent import solve
from birds.harness.terminal_history import Window, size

FORMAT = ShellFormat("Controlled", {"type": "function", "function": {"name": "bash"}}, "echo SUBMIT")


def action(*commands):
    calls = [{"id": str(i), "type": "function", "function": {"name": "bash",
              "arguments": json.dumps({"command": c}, ensure_ascii=False)}} for i, c in enumerate(commands)]
    return {"finish_reason": "tool_calls", "message": {"role": "assistant", "content": "", "tool_calls": calls}}


def drive(items, *, execute=None, **kw):
    seen = []
    calls = []

    def query(messages, tools):
        seen.append(messages)
        return items[len(seen) - 1]

    def sandbox(cmd, timeout):
        calls.append(cmd)
        if execute:
            return execute(cmd)
        return {"output": cmd.removeprefix("echo "), "returncode": 0}

    report = run("Verify", query=query, execute=sandbox, shell=FORMAT, **kw)
    return seen, calls, report


def test_independent_one_tool_profile():
    def model(history, schema):
        assert len(schema) == 1 and schema[0]["function"]["name"] == "bash"
        assert "test only" in history[1]["content"]
        if len(history) == 2:
            schema[0]["function"].clear()
            return action("read", "list")
        assert [m["tool_call_id"] for m in history[-2:]] == ["0", "1"]
        return action("echo BIRD_TASK_COMPLETE")

    out = solve("test only", query=model, execute=lambda c, t: {"output": c.split()[-1], "returncode": 0})
    assert out["runs"] == 3 and out["calls"] == 2 and out["stop"] == "answer"
    with pytest.raises(ValueError):
        solve(" ", query=model, execute=None)


@pytest.mark.parametrize("n,text,capacity", [(15, "z" * 9999, 140000), (16, "語" * 9999, 920000),
                                             (14, "🚲" * 11000, 64000)])
def test_long_groups_are_complete_and_sized(n, text, capacity):
    def execute(cmd):
        if cmd == FORMAT.submit:
            return {"output": "SUBMIT", "returncode": 0}
        return {"output": text, "returncode": int(cmd), "timed_out": int(cmd) == n - 1}

    seen, calls, result = drive([action(*map(str, range(n))), action(FORMAT.submit)], execute=execute,
                                window_chars=capacity)
    assert result["reduced_groups"] == 1 and len(calls) == n + 1
    assert size(seen[1]) <= capacity
    for i, row in enumerate(seen[1][3:]):
        receipt = json.loads(row["content"])
        assert row["tool_call_id"] == str(i) and receipt["returncode"] == i
        assert receipt["truncated"] and receipt["tail"] and receipt["head"]
        if i == n - 1:
            assert receipt["timed_out"]


def test_short_neighbors_and_previous_turn_survive_a_noisy_result():
    seen, _, result = drive([action("previous"), action("short", "noisy", "last"), action(FORMAT.submit)],
        execute=lambda c: {"output": "z"*8000 if c=="noisy" else c.removeprefix("echo "), "returncode": 0},
        window_chars=4096)
    assert result["dropped_groups"] == 0
    assert size(seen[-1]) <= 4096
    receipts = [json.loads(x["content"]) for x in seen[-1] if x["role"] == "tool"]
    assert [r.get("output") for r in receipts] == ["previous", "short", None, "last"]
    assert receipts[2]["truncated"]


def test_invalid_or_unrepresentable_envelopes_never_start_a_batch():
    for field in ("reasoning", "content", "function_call"):
        row = action("write")
        row["message"][field] = "\udc81" if field != "function_call" else {}
        _, calls, report = drive([row, action(FORMAT.submit)], continuation="reasoning")
        assert calls == [FORMAT.submit] and report["rejected"] == 1
    for cmd in ("語" * 50000, "a" * 3900):
        _, calls, result = drive([action("write", cmd), action(FORMAT.submit)], window_chars=4096)
        assert calls == [FORMAT.submit] and result["rejected"] == 1


def test_missing_delivery_gives_one_review_no_fake_tool_output():
    seen, calls, report = drive([action(FORMAT.submit)] * 2, audit=lambda: True)
    assert calls == [FORMAT.submit] * 2
    assert json.loads(seen[1][-2]["content"])["output"] == "SUBMIT"
    assert seen[1][-1]["role"] == "user"
    assert report["stop"] == "unverified" and report["review"] == 1


def test_clipped_receipts_cannot_submit_or_establish_a_cycle():
    seen, _, report = drive([action(FORMAT.submit)] * 6, max_steps=6,
        execute=lambda _: {"returncode": 0, "output": "SUBMIT", "capture_incomplete": True})
    assert report["stop"] == "budget" and not report.get("repeated")
    assert json.loads(seen[1][-1]["content"])["capture_incomplete"]


def test_meter_matches_json_and_prior_snapshots_are_isolated():
    history = Window([{"role": "system", "content": "s"}], "reasoning", 4096)
    for i in range(50):
        msg = {"role": "assistant", "reasoning": "x"*600, "content": "🚲" * i}
        history.append([msg])
        sent = history.messages()
        assert size(sent) == history.total <= 4096
        snapshot = deepcopy(sent)
        sent[0].clear()
        assert history.messages() == snapshot
    assert history.stripped and history.dropped
