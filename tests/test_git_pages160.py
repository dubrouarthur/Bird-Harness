"""Saved pages from one admitted direct Git turn. Synthetic receipts only."""

import base64
import hashlib
import json
import re
import zlib

import pytest

from birds import standalone as cli
from birds.harness import guard

TRIPLE = tuple({"name": "project_run", "arguments": {"command": "cat " + name}}
               for name in ("a.txt", "b.txt", "c.txt"))


def pointer(message):
    return json.loads(re.search(r"via project_output (\{[^}]+\})", message)[1])


def test_first_link_survives_until_the_next_decision(monkeypatch):
    ref = hashlib.sha256(b"main").hexdigest()
    commands, requests = [], []

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "r0"}
        if kind == "git_receipt":
            return {"head": "r0", "oid": "a" * 40, "ref": ref, "branch": "main",
                    "branches": {ref: "a" * 40}, "status": "clean", "changed": False}
        assert kind == "project_run"
        commands.append(args["command"])
        text = "line\n" * 1000 + "hidden " + args["command"] + "\n" + "tail\n" * 2400
        preview = text[:4000] + "\n[... bytes omitted ...]\n" + text[-7000:]
        return {"head": "r0", "output": preview, "page_capture": text, "omitted": True,
                "exit": 0, "timed_out": False}

    def send(payload, timeout):
        requests.append(payload)
        if len(requests) == 1:
            calls = TRIPLE
        elif len(requests) == 2:
            results = [m["content"] for m in payload["messages"] if m["role"] == "tool"]
            links = [pointer(text) for text in results]
            assert len({link["id"] for link in links}) == 3
            assert all("hidden cat" not in text for text in results)
            calls = [{"name": "project_output", "arguments": links[0]}]
        else:
            return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}
        tools = [{"type": "function", "id": f"call_{i}", "function": call} for i, call in enumerate(calls)]
        return {"choices": [{"message": {"tool_calls": tools}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    cli.session("Fix lib.py. Create a new branch from main and commit your changes.",
                direct_git=True, external_limits=True, model="fixture",
                prefix=["isolated"], transport=send, effort="high")
    assert commands == [call["arguments"]["command"] for call in TRIPLE]
    assert any("hidden cat a.txt" in m.get("content", "") for m in requests[2]["messages"] if m["role"] == "tool")


@pytest.mark.parametrize("extra", [0, 1])
def test_group_counts_utf8_bytes_and_never_advertises_an_unavailable_page(extra):
    pages = cli._OutputPages()
    pages.begin_group(TRIPLE)
    texts = ["é\n" * 30000, "à\n" * 30000, "c\n" * 41072 + "x" * extra]
    assert sum(len(t.encode()) for t in texts) == 2 * cli._PAGE_WIRE + extra
    headers = [pages.keep({"page_capture": t, "exit": 0}) for t in texts]
    assert bool(headers[2]) == (extra == 0)
    pages.begin_group(())
    for header, text in zip(headers, texts):
        if header:
            assert pages.read(pointer(header)).endswith(text[4000:8000])
    pages.keep({"page_capture": "later\n" * 2500, "exit": 0})
    assert len(pages.items) == 2
    with pytest.raises(guard.ToolError):
        pages.read(pointer(headers[0]))


def test_repeated_outputs_share_one_handle_and_large_archives_stay_bounded():
    pages = cli._OutputPages()

    def save(char):
        data = (char + b"\n") * 360000
        archive = base64.b64encode(zlib.compress(data, 1)).decode()
        return pages.keep({"page_archive": archive, "exit": 0})

    pages.begin_group(TRIPLE)
    first, duplicate, second = map(save, (b"a", b"a", b"b"))
    assert first == duplicate and len(pages.items) == 2
    pages.begin_group(TRIPLE)
    assert save(b"a") == first and save(b"b") == second
    assert not save(b"c")
    assert pages.read(pointer(first)).endswith("a\n" * 2000)
    assert pages.read(pointer(second)).endswith("b\n" * 2000)
