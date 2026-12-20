"""Public provider fallback format exercised with synthetic, read-only examples."""

import json

import pytest

from birds import standalone as b
from birds.harness.chatroute import call_text

DEMO = call_text("project_read", {"path": "example.py"})
NATIVE = {
    "id": "r",
    "function": {"name": "project_read", "arguments": {"path": "readme.md"}},
}


def reply(content="", finish="stop", calls=None):
    msg = {"content": content}
    if calls is not None:
        msg["tool_calls"] = calls
    return {"choices": [{"message": msg, "finish_reason": finish}]}


def session(monkeypatch, responses):
    observed, sent = [], []

    def rpc(self, kind, args):
        if kind != "head":
            observed.append((kind, args))
        return {"head": "start", "output": "Total lines: 1\n1: demo\n"}

    def send(payload, timeout):
        sent.append(payload)
        assert len(sent) <= len(responses)
        return responses[len(sent) - 1]

    monkeypatch.setattr(b.Project, "rpc", rpc)
    result = b.session(
        "Read the requested file or explain the format.",
        transport=send,
        prefix=[],
        model="fixture",
        effort="high",
        external_limits=True,
    )
    return observed, sent, result


@pytest.mark.parametrize(
    "content",
    [
        "</think>"
        + DEMO.split("<tool_call>")[-1].replace(
            "<function=", "<fun<think>…</think>ction="
        ),
        DEMO,
        DEMO.rstrip().removesuffix("</tool_call>"),
        DEMO.split("</function>")[0],
        DEMO.replace("<function=", "<fun<|im_end|>ction="),
        DEMO.replace("</function>", "<parameter=path>other</parameter>\n</function>"),
        "Demo\n```xml\n" + DEMO,
        "```xml\n" + DEMO + "\n```\n" + DEMO,
        [{"type": "text", "text": DEMO[:11]}, {"type": "text", "text": DEMO[11:]}],
    ],
)
@pytest.mark.parametrize("end", ["stop", "length", None])
def test_retry_existing_budget_never_executes_ambiguous_prose(
    monkeypatch, content, end
):
    actions, sent, result = session(
        monkeypatch,
        [reply(content, end), reply("", "tool_calls", [NATIVE]), reply("Done.")],
    )
    assert actions == [("project_read", {"path": "readme.md"})]
    assert len(sent) == 3 and result["stop"] == "answer"
    note = json.dumps(sent[1]["messages"])
    assert "structured tool call" in note and "example.py" not in note


@pytest.mark.parametrize(
    "content",
    [
        "Example:\n```xml\n" + DEMO + "\n```",
        "~~~\n" + DEMO + "\n~~~",
        "The name is `<tool_call>`.",
        "See `<function=project_read>`.",
    ],
)
def test_closed_example_is_only_displayed(monkeypatch, content):
    actions, sent, result = session(monkeypatch, [reply(content)])
    assert not actions and len(sent) == 1
    assert result["answer"] == content


def test_repeated_text_cannot_loop(monkeypatch):
    actions, sent, result = session(monkeypatch, [reply(DEMO)] * 4)
    assert not actions and len(sent) <= 3 and "example.py" not in result["answer"]


def test_ambiguous_batch_does_not_run_a_subset(monkeypatch):
    actions, sent, result = session(
        monkeypatch, [reply(DEMO, "tool_calls", [NATIVE]), reply("No action.")]
    )
    assert not actions and len(sent) == 2 and result["answer"] == "No action."


@pytest.mark.parametrize(
    "content",
    [
        '{"name":"project_read","arguments":{"path":"example.py"}}',
        '```json\n{"name":"project_read","arguments":{"path":"example.py"}}\n```',
        'project_read(path="example.py")',
        '```xml\n<tool_call>{"name":"project_read","arguments":{"path":"example.py"}}</tool_call>\n```',
    ],
)
def test_examples_cannot_be_salvaged_from_native_prose(monkeypatch, content):
    actions, sent, result = session(monkeypatch, [reply(content)])
    assert not actions and len(sent) == 1
    assert result["answer"] == content
