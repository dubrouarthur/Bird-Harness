"""Adapter contract. Native arguments are data, never a second textual request."""
import hashlib
import json

import pytest

from birds import standalone as cli
from birds.canvas import work
from birds.harness import chatroute


def action(name, args, index=0):
    return {"id": f"native-{index}", "index": index,
            "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}


def response(*calls, reason="tool_calls", text=""):
    return {"choices": [{"message": {"tool_calls": list(calls), "content": text},
                         "finish_reason": reason}]}


@pytest.mark.parametrize("body", [
    "a\nb", "'abc'\n\"quote\"", "<div>", "</think>", "</function>", "</parameter>",
    "<tool_call>", "xml <parameter=x>\nok", "a <|im_end|> b", "a & b", "数字😀",
    '{"b":1}', "false", "  null\n", "a\r\nb\r\n",
])
@pytest.mark.parametrize("name", ["project_write", "project_edit"])
def test_writes_are_lossless(monkeypatch, name, body):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Native tool arguments passed through the text serializer")
    monkeypatch.setattr(chatroute, "call_text", forbidden)
    arg = {"path": "notes.txt"}
    if name == "project_write":
        arg["content"] = body
    else:
        arg["edits"] = [{"old": "prior", "new": body}]
    text, reason, extra = cli.decode_response(response(action(name,arg)), native=True, repo_tools=True)
    assert not text and reason == "tool_calls" and isinstance(extra["validated_calls"], work.NativeCalls)
    assert extra["validated_calls"].calls == ({"name": name, "arguments": arg},)


@pytest.mark.parametrize("bad", ["duplicate", "cut", "mixed", "unknown", "bad_args", "index", "echo", "bad_utf8"])
def test_native_rejects_complete_batch(bad):
    calls = [action("project_read", {"path":"before"}), action("project_read", {"path":"after"},1)]
    if bad == "duplicate":
        calls[1]["id"] = calls[0]["id"]
    if bad == "mixed":
        calls[1] = action("project_run",{"command":"echo after"},1)
    if bad == "unknown":
        calls[1] = action("other",{},1)
    if bad == "bad_args":
        calls[1]["function"]["arguments"] = '{"path":"a","path":"b"}'
    if bad == "bad_utf8":
        calls[1]["function"]["arguments"] = '{"path":"\\ud800"}'
    if bad == "index":
        calls[1]["index"] = 0
    data = response(*calls, reason="length" if bad=="cut" else "tool_calls",
                    text="<tool_call>" if bad=="echo" else "")
    text, _, extra = cli.decode_response(data, native=True, repo_tools=True)
    assert not text and "validated_calls" not in extra
    assert "cut_call" in extra or extra.get("incomplete_tool_batch")


def test_native_ids_are_stable_across_windows_and_repairs(monkeypatch):
    state = {"events": [], "payloads": []}
    ref = hashlib.sha256(b"main").hexdigest()
    def rpc(self, kind, args):
        if kind == "head":
            return {"head":"initial"}
        if kind == "git_receipt":
            return dict(head="initial", status="clean", oid="a"*40, changed=False,
                        ref=ref, branch="main", branches={ref:"a"*40})
        assert kind == "project_read"
        state["events"].append(args["path"])
        return dict(head="initial", output=f"Total lines: 1\n1: example {args['path']}")

    def send(payload, timeout):
        state["payloads"].append(payload)
        n = len(state["payloads"])
        pending, ids = [], []
        for message in payload["messages"]:
            if message["role"] == "tool":
                assert message["tool_call_id"] == pending.pop(0)
            else:
                assert not pending
                for c in message.get("tool_calls",[]):
                    ids.append(c["id"])
                    pending.append(c["id"])
        assert len(set(ids)) == len(ids) and not pending
        assert all(cid.startswith("bird_") for cid in ids)
        if ids:
            assert ids[:2] == state.setdefault("first", ids[:2])
        if n == 1:
            return response(action("project_read", {"path":"a"}), action("project_read",{"path":"b"},1))
        if n == 2:
            return response(action("project_read", {"path":"rejected"}),action("project_run",{"command":"pwd"},1))
        if n == 3:
            assert payload["parallel_tool_calls"] is False
            return response(action("project_read", {"path":"c"}))
        assert n < 8
        data = response(reason="stop", text="Review.")
        data["usage"] = {"validated_calls":{"calls":[{"name":"project_write"}]}}
        return data

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    out = cli.session("Fix calc on a new branch from main and commit your changes.", model="fixture",
                      effort="high", prefix=["env"], transport=send, external_limits=True)
    assert state["events"] == ["a","b","c"] and out["outstanding"]
    assert out["work_counters"]["malformed_calls"] == 1
