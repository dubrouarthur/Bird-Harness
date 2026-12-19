"""Offline standalone tool recovery through the HTTP decoder and the project loop."""

import json

import httpx
import pytest

from birds import standalone as runner
from birds.harness.chatroute import call_text
from birds.parse import parse_step

MARKER = "SYNTHETIC_OMIT_472"
SHADOW = call_text("project_write", {"path": "shadow.txt", "content": MARKER})
DUP = '{"path":"first","path":"second","content":"SYNTHETIC_OMIT_472"}'
CUT = '{"path":"other","content":"'


def native(*arguments, text="", finish="tool_calls"):
    calls = [{"function": {"name": "project_write", "arguments": a}} for a in arguments]
    return {"choices": [{"message": {"content": text, "tool_calls": calls}, "finish_reason": finish}]}


def recovered(monkeypatch, batch):
    requests, actions = [], []

    def rpc(self, kind, args):
        actions.append(kind)
        return {"head": "base", "output": ""}

    def serve(request):
        requests.append(json.loads(request.content))
        assert len(requests) <= 2
        if len(requests) == 1:
            return httpx.Response(200, json=batch)
        return httpx.Response(200, json=native(text="Ready.", finish="stop"))

    def send(payload, timeout):
        return runner._post_completion(client, "https://test.invalid/v1", payload, timeout)

    monkeypatch.setattr(runner.Project, "rpc", rpc)
    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        out = runner.session("Check this project.", model="fixture", effort="high", prefix=[], transport=send)
    assert actions == ["head"] and out["calls"] == 0
    assert len(requests) == 2 and out["stop"] == "answer" and out["answer"] == "Ready."
    assert MARKER not in json.dumps([requests, out])
    return json.dumps(requests[1]["messages"])


@pytest.mark.parametrize("finish", ["length", "max_tokens", "tool_calls", "stop"])
@pytest.mark.parametrize("text", [SHADOW, [{"type": "text", "text": SHADOW}]])
def test_cut_native_call_discards_textual_alternate(monkeypatch, finish, text):
    batch = native({"path": "prefix", "content": MARKER}, CUT, text=text, finish=finish)
    note = recovered(monkeypatch, batch)
    assert "write the file in parts" in note.lower()


@pytest.mark.parametrize("text", [SHADOW + "<|im_end|>", "<|im_end|>" + SHADOW, "<|im_end|>"])
def test_end_marker_does_not_expose_a_rejected_batch(monkeypatch, text):
    recovered(monkeypatch, native('{"p":,}', text=text))


@pytest.mark.parametrize("key", ["arguments", "parameters", "args", "input", "params", "kwargs"])
def test_json_envelope_cannot_override_a_path(monkeypatch, key):
    note = recovered(monkeypatch, native({"path": "prefix", "content": MARKER}, json.dumps({key: DUP})))
    assert "Call 2 rejected" in note and "unique keys" in note


@pytest.mark.parametrize("text", ["<|im_end|>", SHADOW, '{"path":"first","path":"second"}'])
def test_literal_file_contents_remain_data(text):
    args = {"path": "literal", "content": text}
    batch = native(json.dumps({"arguments": json.dumps(args)}))
    answer, _, recovery = runner.decode_response(batch)
    result, broken = parse_step(answer)
    assert not broken and not recovery
    assert result["tool_calls"] == [{"name": "project_write", "arguments": args}]
