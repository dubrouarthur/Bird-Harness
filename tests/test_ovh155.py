"""Endpoint compatibility and serial repair never bypass local group validation."""

import copy
import json

import httpx
import pytest

from birds import standalone as bird

OVH = "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions"
DEEP = "DeepSeek-V4.1-Flash-1017"


@pytest.mark.parametrize(
    "url,model,flag,drop",
    [
        (OVH, DEEP, False, True),
        (OVH.replace("/v1", ":443/v1"), DEEP, False, True),
        (OVH, DEEP, True, False),
        (OVH, DEEP, 0, False),
        (OVH, "Qwen4-35B-A3B", False, False),
        (OVH.replace("net/", "net.example/"), DEEP, False, False),
        (OVH.replace("https:", "http:"), DEEP, False, False),
        (OVH.replace("/v1/", "/other/v1/"), DEEP, False, False),
        ("https://router.huggingface.co/v1/chat/completions", DEEP, False, False),
    ],
)
def test_decode_flag_is_destination_specific(url, model, flag, drop):
    payload = {
        "model": model,
        "tools": [{"type": "function"}],
        "messages": [],
        "parallel_tool_calls": flag,
    }
    original = copy.deepcopy(payload)
    sent = []

    def serve(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": []})

    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        assert bird._post_completion(client, url, payload, 2) == {"choices": []}
    assert payload == original
    if drop:
        original.pop("parallel_tool_calls")
    assert sent == [original]


def test_no_http_replay_even_on_refusal():
    seen = []

    def serve(request):
        seen.append(json.loads(request.content))
        return httpx.Response(400, json={"error": {"message": "bad option"}})

    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        with pytest.raises(httpx.HTTPStatusError):
            bird._post_completion(
                client, OVH, {"model": DEEP, "parallel_tool_calls": False}, 2
            )
    assert seen == [{"model": DEEP}]


def test_mixed_batch_rejected_before_dispatch_even_on_ovh(monkeypatch):
    prompts, actions = [], []

    def rpc(self, name, args):
        if name == "head":
            return {"head": "base"}
        if name == "git_receipt":
            return dict(
                head="base", status="clean", oid="a" * 40, branch="main", changed=False
            )
        actions.append(name)
        assert name == "project_read"
        return dict(head="base", output="Total lines: 1\n1: pass\n")

    def send(p, timeout):
        wire = bird._completion_payload(OVH, p)
        prompts.append(wire)
        assert "parallel_tool_calls" not in wire
        if len(prompts) > 2:
            return {
                "choices": [
                    {"finish_reason": "stop", "message": {"content": "Incomplete."}}
                ]
            }
        actions = [("project_read", {"path": "module.py"})]
        if len(prompts) == 1:
            actions += [("project_run", {"command": "git branch --show-current"})]
        calls = [
            {"type": "function", "function": {"name": n, "arguments": json.dumps(a)}}
            for n, a in actions
        ]
        return {
            "choices": [
                {"finish_reason": "tool_calls", "message": {"tool_calls": calls}}
            ]
        }

    monkeypatch.setattr(bird.Project, "rpc", rpc)
    result = bird.session(
        "Fix and commit your changes.",
        model=DEEP,
        effort="default",
        transport=send,
        prefix=[],
        external_limits=True,
        record_decisions=True,
    )
    assert actions == ["project_read"]
    assert "Tool batches:" in prompts[0]["messages"][0]["content"]
    assert result["decision_log"]["events"][1]["reason"] == "mixed_actions"
    assert result["decision_log"]["events"][2]["mode"] == "single_repair"
