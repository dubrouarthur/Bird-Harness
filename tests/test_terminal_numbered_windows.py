"""Numbered terminal inspections are observations, never a new command permission."""
import json

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules


def window(first=1, tag="alpha"):
    command = f"nl -ba module.py | sed -n '{first},{first + 1}p'"
    body = f"{first:6d}\tdef convert_{tag}_temperature(value):\n{first + 1:6d}\t    return abs(value) + 10\n"
    return command, body


def inspect(mem, command, body, **overrides):
    args = {"command": command}
    receipt = {"head": "a", "command": command, "complete": True, "ok": True, "exit": 0, **overrides}
    project = {"head": "a", "last_run": receipt}
    before = receipt.copy()
    observed = rules.terminal_source(project, mem, "a", args, "exit 0\n" + body)
    assert project == {"head": "a", "last_run": before}
    return observed


def test_numbered_windows_share_the_single_file_index():
    mem = {}
    cmd, body = window()
    assert rules.literal_source(cmd, "") is None
    assert inspect(mem, cmd, body)
    assert not inspect(mem, cmd, body)
    plain = "".join(line.split("\t", 1)[1] for line in body.splitlines(keepends=True))
    assert not inspect(mem, "sed -n '1,2p' module.py", plain)
    assert inspect(mem, *window(3, "beta"))
    # Varying only line numbers must still hit the normalized output guard.
    assert not inspect(mem, *window(5, "beta"))
    assert "temperature" not in repr(mem)


@pytest.mark.parametrize("change", [
    {"complete": False}, {"ok": False}, {"exit": 1}, {"exit": False}, {"head": "old"},
    {"timed_out": True}, {"unverified": True}, {"background": True}, {"capture_incomplete": True},
    {"changed_during_run": True}, {"directory": "src"}, {"error": "failed"},
])
def test_bad_receipts_cannot_add_coverage(change):
    mem = {}
    assert not inspect(mem, *window(), **change)
    assert not mem


@pytest.mark.parametrize("reader", [
    "cat module.py", "nl -b a module.py", "nl -ba ../module.py", "nl -ba $FILE",
    "nl -ba module.py | cat", "cd app && nl -ba module.py", "nl -ba module.py; echo ok",
])
def test_no_general_pipeline_or_expansion(reader):
    command, body = window()
    mem = {}
    assert not inspect(mem, command.replace("nl -ba module.py", reader), body)
    assert not mem


def test_complete_numbering_and_clean_capture_are_required():
    cmd, body = window()
    first, second = body.splitlines(keepends=True)
    for malformed in (first, second + first, first * 2, first + "nl: missing file\n",
                      body.replace("\t", " "), body + second, "[stderr]" + body,
                      body.replace("temperature", "bytes omitted"), body.replace("value", "project_output")):
        mem = {}
        assert not inspect(mem, cmd, malformed)
        assert not mem


@pytest.mark.parametrize("numbered", [True, False])
def test_distinct_numbered_windows_reach_the_ninth_command(monkeypatch, numbered):
    calls, requests = [], []
    commands = {}
    for i, tag in enumerate("abcdefghi"):
        cmd, body = window(1 + i * 2, tag)
        if not numbered:
            cmd = cmd.replace("nl -ba", "cat")
            body = "".join(line.split("\t", 1)[1] for line in body.splitlines(keepends=True))
        commands[cmd] = body

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "a"}
        assert kind == "project_run"
        calls.append(args["command"])
        return {"head": "a", "output": commands[calls[-1]], "exit": 0, "timed_out": False}

    def send(payload, timeout):
        i = len(requests)
        requests.append(payload)
        if i >= len(commands):
            assert i < len(commands) + 3
            return {"choices": [{"message": {"content": "Inspection ended."}, "finish_reason": "stop"}]}
        args = {"command": list(commands)[i]}
        call = {"id": f"step{i}", "type": "function",
                "function": {"name": "project_run", "arguments": json.dumps(args)}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    cli.session("Inspect the sections of module.py.", model="fixture", effort="high", prefix=[],
                transport=send, external_limits=True)
    assert calls == list(commands)[:9 if numbered else 8]
