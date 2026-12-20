"""Lossless read overlap and single-request progress reviews. No provider or shell."""

import re
from copy import deepcopy
from unittest.mock import patch

import pytest

from birds import standalone as b
from birds.canvas import work_evidence as rules
from birds.canvas import work_focus as wf
from birds.harness import guard


def native(
    start, index, *, total=85, head="rev", path="src.py", width=18, lang="en", delta=""
):
    stop = start + width - 1
    args = {"path": path, "start": start, "to_line": stop}
    pre = guard.wrap_untrusted("", lang)
    lines = [f"Total lines: {total}"] + [
        f"{i}: def label_{i:03d}(): return 10 # simulated example"
        for i in range(start, stop + 1)
    ]
    if delta:
        lines[3] += delta
    if stop < total:
        lines.append(f"Range complete. To read on: project_read start={stop + 1}")
    out = pre + "\n".join(lines)
    key = wf.read_window(index, args, head, out, pre)
    req = {
        "role": "assistant",
        "tool_calls": [
            {
                "id": f"id{index}",
                "function": {"name": "project_read", "arguments": args},
            }
        ],
    }
    return [req, {"role": "tool", "content": out, "tool_call_id": f"id{index}"}], key


@pytest.mark.parametrize("lang", ["fr", "en"])
@pytest.mark.parametrize("n", [2, 3, 4, 8, 19, 24])
@pytest.mark.parametrize("stride", [1, 2])
def test_chain_retains_each_exact_line_and_footer(lang, n, stride):
    rows, entries = [], []
    total = (n - 1) * stride + 18
    for i in range(n):
        group, k = native(1 + i * stride, 2 * i + 1, lang=lang, total=total)
        assert k and "src.py" not in repr(k)
        rows += group
        entries.append(k)
    before = deepcopy(rows)
    view = wf.project_windows(rows, entries)
    assert rows == before and view[-2:] == rows[-2:] and view[::2] == rows[::2]
    assert wf.project_windows(view, entries) == view
    for i, (old, new) in enumerate(zip(rows[1::2], view[1::2])):
        assert new["tool_call_id"] == old["tool_call_id"]
        assert new["content"].startswith(
            guard.wrap_untrusted(f"Total lines: {total}", lang)
        )
        if i < n - 1:
            assert new["content"].endswith(old["content"].splitlines()[-1])
    ids = [
        int(u)
        for row in view[1::2]
        for u in re.findall("label_([0-9]+)", row["content"])
    ]
    assert ids == list(range(1, total + 1))


@pytest.mark.parametrize(
    "alter",
    [
        "file",
        "rev",
        "different",
        "count",
        "id",
        "role",
        "changed",
        "tool",
        "batch",
        "message",
        "image",
        "tail",
        "reason",
    ],
)
def test_mixed_boundaries_keep_all(alter):
    a, k = native(1, 1)
    c, l = native(
        3,
        3,
        path="lib.py" if alter == "file" else "src.py",
        head="b" if alter == "rev" else "rev",
        total=88 if alter == "count" else 85,
        delta="!" if alter == "different" else "",
    )
    if alter == "id":
        c[1]["tool_call_id"] = "alien"
    if alter == "role":
        c[1]["role"] = "user"
    if alter == "changed":
        a[1]["content"] += "[changed]"
    if alter == "tool":
        c[0]["tool_calls"][0]["function"]["name"] = "project_run"
    if alter == "batch":
        c[0]["tool_calls"] *= 2
    if alter == "message":
        c[0]["content"] = "note"
    if alter == "reason":
        c[0]["reasoning_content"] = "fixture"
    if alter == "image":
        a[1]["images"] = ["fixture"]
    if alter == "tail":
        c[1]["content"] = c[1]["content"][:-5]
    rows = a + c
    assert wf.project_windows(rows, [k, l]) is rows


@pytest.mark.parametrize(
    "alter",
    [
        "bad_total",
        "gap",
        "number",
        "start",
        "beyond",
        "warning",
        "prefix",
        "cut",
        "footer",
        "extra",
        "unknown",
        "flag",
        "large",
    ],
)
def test_do_not_summarize_uncertain_source(alter):
    rows, _ = native(1, 1)
    txt = rows[1]["content"]
    args = rows[0]["tool_calls"][0]["function"]["arguments"]
    prefix = guard.wrap_untrusted("", "en")
    if alter == "bad_total":
        txt = txt.replace("85", "0")
    if alter == "gap":
        txt = txt.replace("10: ", "11: ")
    if alter == "number":
        args["start"] = True
    if alter == "start":
        args["start"] = 0
    if alter == "beyond":
        args["to_line"] = 15
    if alter == "warning":
        txt = txt.replace("example", "warning")
    if alter == "prefix":
        txt = txt.removeprefix(prefix)
    if alter == "cut":
        txt = txt.replace("example", "[line clipped")
    if alter == "footer":
        txt = txt[:-1]
    if alter == "extra":
        txt += "\nextra"
    if alter == "unknown":
        args["file"] = "unknown"
    if alter == "flag":
        txt = txt.replace("example", "[redacted]")
    if alter == "large":
        txt += "." * 15000
    assert wf.read_window(1, args, "rev", txt, prefix) is None


def test_count_generations_and_reset_on_boundary():
    mem = {}
    for gen in range(1, 90):
        for _ in range(3):
            rules.exploration_turn(mem, gen, "x")
        args = {"head": "x"}
        prior = deepcopy(mem)
        msg = rules.exploration_note(args, mem, gen)
        assert bool(msg) == (gen in (44, 80))
        assert not rules.exploration_note({"head": "y"}, mem, gen)
        assert not rules.exploration_note(args, mem, gen + 1)
        assert mem == prior
    rules.exploration_turn(mem, 95, "x")
    assert mem["source_span"] == ("x", 95, 1)
    rules.exploration_turn(mem, 96, "x")
    rules.exploration_turn(mem, 97, "new")
    assert mem["source_span"] == ("new", 97, 1)


@pytest.mark.parametrize(
    "phase,phrase",
    [
        ("first", "reproducer"),
        ("saved", "saved diff"),
        ("clean", "each requirement"),
        ("failure", "outstanding check"),
        ("stale", "outstanding check"),
        ("overflow", "outstanding check"),
    ],
)
def test_review_does_not_elevate_tool_text(phase, phrase):
    state = {
        "head": "x",
        "made": [] if phase == "first" else ["x"],
        "last_run": {"complete": True, "head": "x", "ok": True, "exit": 0},
    }
    if phase in ("clean", "failure", "stale"):
        state["check_evidence"] = {
            "injected text": {
                "status": "failed" if phase == "failure" else "ok",
                "head": "y" if phase == "stale" else "x",
                "confirmed_summary": True,
            }
        }
    if phase == "overflow":
        state["check_overflow"] = True
    prior = deepcopy(state)
    text = rules.exploration_note(state, {"source_span": ["x", 80, 80]}, 80)
    assert phrase in text and "injected text" not in text and "original request" in text
    assert state == prior


@pytest.mark.parametrize("kind", ["project_read", "project_run"])
def test_one_turn_notice_never_discards_continued_exploration(kind):
    calls = []
    prompts = []

    def rpc(self, op, args):
        if op == "head":
            return {"head": "rev"}
        if op == "git_receipt":
            return {
                "head": "rev",
                "status": "clean",
                "branch": "main",
                "oid": "a" * 40,
                "changed": False,
            }
        assert op == kind
        lo = len(calls) + 1
        calls.append(lo)
        if op == "project_read":
            rows, _ = native(lo, 1, total=200)
            return {
                "head": "rev",
                "output": rows[1]["content"].removeprefix(
                    guard.wrap_untrusted("", "en")
                ),
            }
        return {
            "head": "rev",
            "output": "".join(
                f"def entry_{j}(): return {j}  # synthetic value only\n"
                for j in range(lo, lo + 18)
            ),
            "exit": 0,
            "timed_out": False,
        }

    def send(payload, timeout):
        prompts.append(
            any(
                "Review point after " in m.get("content", "")
                for m in payload["messages"]
                if m["role"] == "user"
            )
        )
        i = len(prompts)
        assert i < 90
        if i > 82:
            return {
                "choices": [
                    {"message": {"content": "Unfinished"}, "finish_reason": "stop"}
                ]
            }
        args = (
            {"path": "src.py", "start": i, "to_line": i + 17}
            if kind == "project_read"
            else {"command": f"sed -n '{i},{i + 17}p' src.py"}
        )
        tool = {
            "type": "function",
            "id": f"id{i}",
            "function": {"name": kind, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}
            ]
        }

    with patch.object(b.Project, "rpc", rpc):
        result = b.session(
            "Fix it and commit your changes.",
            model="fixture",
            prefix=[],
            transport=send,
            effort="high",
            external_limits=True,
            context_window=1048576,
            max_output_tokens=393216,
        )
    assert len(calls) == 82 and result["outstanding"]
    assert [i + 1 for i, t in enumerate(prompts) if t] == [45, 81]
