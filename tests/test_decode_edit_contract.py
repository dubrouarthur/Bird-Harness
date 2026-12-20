"""Public synthetic decoder cases. No provider, network or real user files."""
import json
from copy import deepcopy

import pytest

from birds import standalone as runner
from birds.canvas import work
from birds.parse import parse_step

PATH = "sample.py"
PAIR = {"old": "total = 1", "new": "total = 2", "line": 2}
OMIT = "REJECTED_FAKE_FILE"
VALID = {"path": PATH, "edits": [PAIR]}


def action(name, args):
    return {"function": {"name": name, "arguments": args}, "type":"function"}


def response(*calls, reason="tool_calls", prose=""):
    return {"choices":[{"message":{"content":prose, "tool_calls":list(calls)},"finish_reason":reason}]}


def variants(pair=PAIR):
    return [
        {"path":PATH, "edits":[pair]},
        {"path":PATH, "edits":json.dumps([pair])},
        {"path":PATH, "edits":pair},
        {"path":PATH, "edits":json.dumps(pair)},
        {"path":PATH, **pair},
    ]


@pytest.mark.parametrize("args", variants())
@pytest.mark.parametrize("wire", [False, True])
def test_exact_edit_wire_variants_have_identical_round_trip(args, wire):
    raw = json.dumps(args) if wire else args
    packet = response(action("project_edit",raw))
    copy = deepcopy(packet)
    text, reason, meta = runner.decode_response(packet)
    assert packet == copy and reason == "tool_calls" and not meta
    parsed, broken = parse_step(text)
    assert not broken and parsed["tool_calls"] == [{"name":"project_edit","arguments":VALID}]


@pytest.mark.parametrize("alternative", [
    {"old": "start <tool_call> end", "new": "''</parameter>''"},
    {"old": "hello", "new": "42"},
    {"old": '<think>sample</think>', "new": ""},
    {"old": 'value\r\n', "new": "漢字 😀\n"},
])
def test_source_data_and_selected_line_are_not_reinterpreted(alternative):
    for variant in variants(alternative):
        text, _, issue = runner.decode_response(response(action("project_edit",variant)))
        assert not issue
        parsed, broken = parse_step(text)
        assert not broken
        assert parsed["tool_calls"] == [{"name":"project_edit", "arguments":{"path":PATH,"edits":[alternative]}}]


BAD = [
    {"path":PATH,"edits":[]}, {"path":PATH,"edits": [{}]}, {"path":PATH,"edits": [PAIR]*21},
    {"path":PATH,"edits":[{"old":"  ","new":"something"}]}, {"path":PATH,"edits":[{"old":"x","new":"x"}]},
    {"path":PATH,"edits": {"old":"x","new":False}}, {"path":PATH,"edits":{**PAIR, "replace_all":True}},
    {"path":PATH,"edits":{**PAIR,"line":"2"}}, {"path":PATH,"edits":[{**PAIR,"line":2.0}]},
    {"path":PATH,"edits":{**PAIR,"line":False}}, {"path":PATH,"edits":{**PAIR,"line":0}},
    {"path":PATH,"edits":{**PAIR,"line":-1}}, {"path":PATH,"old":"x"}, {"path":PATH,"new":"z"},
    {"path":PATH,"edits": '[{"old":"a","old":"b","new":"c"}]'},
    {"path":PATH,"edits": '{"old":"x","new":"y","line":2,"line":3}'},
    {"path":PATH,"edits": '[{"old":"x","new":"y"}]garbage'},
    {"path":PATH,"edits": '[{"old":"x","new":"y"}'},
    {"path":PATH,"edits": json.dumps(json.dumps([PAIR]))},
    {"path":PATH,"edits": [{"old":"x","new":"y"}, {"old":"z","new":None}]},
    {"path":PATH, "edits":[PAIR],**PAIR}, {"path":PATH, "args": PAIR, **PAIR},
    {"path":PATH, "old_text":"x", "new_text":"y"},
    {"path":PATH, "old":"x", "new":"y", "line": 0.1},
    {"path":PATH, "edits": [{"old": "x", "new":"y", "path":OMIT}]},
]


@pytest.mark.parametrize("bad", BAD)
def test_invalid_tail_cannot_apply_even_the_first_write(bad):
    packet = response(action("project_write", {"path":"before","content":OMIT}),action("project_edit",bad))
    text, _, meta = runner.decode_response(packet, diagnostics=True)
    assert not text and meta["incomplete_tool_batch"]
    assert meta["batch_issue"] == {"kind":"edit", "position":2, "missing":None}
    for lang in ("fr","en"):
        hint = work._native_retry(meta["batch_issue"],lang)
        assert OMIT not in hint and PATH not in hint and "old" in hint and "line" in hint


def test_overflow_is_actionable_without_partial_execution_or_schema_constant():
    packet = response(*[action("project_edit", VALID)]*4)
    text, _, meta = runner.decode_response(packet, diagnostics=True)
    assert not text and meta["batch_issue"]["kind"] == "overflow"
    assert "next necessary action" in work._native_retry(meta["batch_issue"],"en")


def test_unknown_names_do_not_authorize_an_edit_or_shell():
    for name in ("project_write","project_run","edit","project_edit_other"):
        text, _, meta = runner.decode_response(response(action(name, variants()[-1])))
        assert not text and meta["incomplete_tool_batch"]


def test_truncated_editor_message_is_never_unwrapped():
    text, _, meta = runner.decode_response(response(action("project_edit", variants()[-1]),reason="length"))
    assert not text and meta == {"cut_call":{"name":"project_edit"}}


def run_fixture(monkeypatch, args):
    """If the first call is refused, simulate a provider repeating the same shape."""
    requests, writes = [], []
    def rpc(self, kind, options):
        if kind == "head":
            return {"head":str(len(writes))}
        if kind == "project_write":
            writes.append(options["content"])
            return {"head":str(len(writes)), "output":"saved"}
        if kind == "project_read":
            return {"head":str(len(writes)), "output":"total = 1\ntotal = 1\n"}
        assert kind == "project_run" and options["command"] == "synthetic check"
        return {"head":str(len(writes)), "output":"checked", "exit":0, "timed_out":False}
    def send(payload, timeout):
        requests.append(payload)
        if not writes:
            assert len(requests) <= 2
            return response(action("project_edit", args))
        if len(requests)==2:
            return response(action("project_run",{"command":"synthetic check"}))
        return response(reason="stop",prose="Verified.")
    monkeypatch.setattr(runner.Project,"rpc",rpc)
    result = runner.session("Update the selected line.",model="fixture",effort="high",prefix=[],transport=send)
    return result["stop"],writes,len(requests)


@pytest.mark.parametrize("args", variants())
def test_simulated_project_edit_preserves_duplicate_line_choice(monkeypatch,args):
    assert run_fixture(monkeypatch,args) == ("answer",["total = 1\ntotal = 2\n"],3)
