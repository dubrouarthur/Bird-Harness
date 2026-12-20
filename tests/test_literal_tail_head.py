"""Known line offsets in completed inspection pipelines carry across tools."""

import shutil
import subprocess

import pytest

from birds import standalone
from birds.canvas import work_evidence as rules


def measure(mem, cmd, body, *, directory="", receipt=None, **extras):
    args = {"command": cmd, "directory": directory, **extras}
    last = {
        "command": cmd.strip(),
        "directory": directory,
        "head": "before",
        "exit": 0,
        "complete": True,
        "ok": True,
    }
    last.update(receipt or {})
    project = {"head": "before", "last_run": last}
    return rules.source_window(project, mem, "before", args, "exit 0\n" + body)


@pytest.mark.parametrize(
    "cmd",
    [
        "tail -n +3 lib.py | head -n 3",
        "head -n 5 lib.py | tail -n +3",
        "tail -n+3 './lib.py'|head -3",
        'head -5 -- "lib.py" | tail -n+3',
        "tail -n +3 -- lib.py | head -n3",
        "head -n5 ./lib.py|tail -n +3",
    ],
)
def test_exact_rows_share_identity_and_track_edits(cmd):
    mem = {}
    assert rules.literal_source(cmd, "") is None
    assert measure(mem, cmd, "a\n\nc\n", directory="src") == (2, 2)
    assert measure(mem, "sed -n '3,5p' src/lib.py", "a\n\nc\n") == (2, 0)
    assert measure(mem, cmd, "a\n\nchanged", directory="src") == (2, 1)
    assert measure(mem, cmd, "a\n\nc\n", directory="other") == (2, 2)
    assert "lib.py" not in repr(mem) and "changed" not in repr(mem)


@pytest.mark.parametrize(
    "cmd",
    [
        "head -n 8 lib.py | tail -3",
        "head -8 lib.py | tail -n 3",
        "head -c 5 lib.py | tail -n+3",
        "tail -n 3 lib.py | head -3",
        "tail -n+03 lib.py | head -3",
        "tail -n+0 lib.py | head -3",
        "tail -n+3 ../lib.py | head -3",
        "tail -n+3 lib.* | head -3",
        "tail -n+3 '$P' | head -3",
        "tail -n+3 a b | head -3",
        "tail -n+3 - | head -3",
        "tail -n+3 lib.py || head -3",
        "tail -n+3 lib.py | head -3 | cat",
        "tail -n+3 lib.py | head -3; true",
        "tail -n+3 lib.py | head -3\n",
        "head -n 1 lib.py | tail -n +3",
        "head -n 6 lib.py | tail -n +3",
        "tail -n+3 lib.py | head -n 1",
        "tail -n+3 lib.py | head -3 >log",
        "head -n 5 lib.py | tail -n +3 # note",
    ],
)
def test_uncertain_windows_leave_no_evidence(cmd):
    mem = {}
    assert measure(mem, cmd, "a\nb\nc\n") is None
    assert mem == {}


@pytest.mark.parametrize(
    "body",
    [
        "a\nb\n",
        "a\nb\nc\nd\n",
        "a\ntail: cannot read\nc",
        "head: error\nb\nc",
        "a\nb\nsh: failure",
        "a\nb\nc\x1b",
        "a\nb\n[truncated output]",
        "\n\n\n",
    ],
)
def test_partial_or_mixed_output_does_not_register_any_row(body):
    mem = {}
    assert measure(mem, "tail -n +3 lib.py | head -n 3", body) is None
    assert mem == {}


@pytest.mark.parametrize(
    "receipt",
    [
        {"complete": False},
        {"exit": 1},
        {"unverified": True},
        {"head": "other"},
        {"timed_out": True},
        {"changed_during_run": True},
        {"background": True},
    ],
)
def test_receipt_must_be_complete_and_current(receipt):
    mem = {}
    assert (
        measure(mem, "head -n 5 lib.py | tail -n +3", "a\nb\nc", receipt=receipt)
        is None
    )
    assert mem == {}


@pytest.mark.skipif(
    not (shutil.which("head") and shutil.which("tail")), reason="needs coreutils"
)
@pytest.mark.parametrize("order", ["tail", "head"])
def test_real_filter_preserves_line_numbers_and_spaces(tmp_path, order):
    (tmp_path / "lib.py").write_text("1\n2\n  a\n\nc\n6\n7\n")
    first, second = (
        (["tail", "-n", "+3"], ["head", "-n", "3"])
        if order == "tail"
        else (["head", "-n", "5"], ["tail", "-n", "+3"])
    )
    left = [*first, "lib.py"]
    rows = subprocess.check_output(left, cwd=tmp_path)
    text = subprocess.check_output(second, cwd=tmp_path, input=rows).decode()
    assert text == "  a\n\nc\n"
    mem = {}
    assert measure(mem, " ".join(left) + " | " + " ".join(second), text) == (2, 2)
    assert measure(mem, "sed -n '3,5p' lib.py", text) == (2, 0)


@pytest.mark.parametrize("order", ["tail", "head"])
@pytest.mark.parametrize("mode", ["nested", "sliding", "numeric"])
def test_model_proposes_nested_or_sliding_views(monkeypatch, order, mode):
    nested = mode == "nested"
    data = [
        f"def index_{i}(): return {7 * i}  # synthetic fixture" for i in range(1, 121)
    ]
    if mode == "sliding":
        # Distinct lexical content, not just varying counters. The normal
        # command observer intentionally ignores changing numbers.
        data = [
            f"def item_{chr(97 + i // 26)}{chr(97 + i % 26)}(): return {7 * i}  # synthetic fixture"
            for i in range(1, 121)
        ]
    plan = {}
    for start in range(1, 97):
        end = 120 if nested else start + 10
        command = (
            f"tail -n +{start} example.py | head -n {end - start + 1}"
            if order == "tail"
            else f"head -n {end} example.py | tail -n +{start}"
        )
        plan[command] = "\n".join(data[start - 1 : end]) + "\n"
    calls = iter(plan)
    received, sent = [], []

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "r0"}
        if kind == "git_receipt":
            return {
                "head": "r0",
                "status": "clean",
                "oid": "a" * 40,
                "branch": "main",
                "changed": False,
            }
        assert kind == "project_run"
        received.append(args["command"])
        return {
            "head": "r0",
            "exit": 0,
            "timed_out": False,
            "output": plan[args["command"]],
        }

    def send(payload, timeout):
        sent.append(len(payload["messages"]))
        assert len(sent) <= 104
        command = next(calls, None)
        if command is None:
            return {
                "choices": [
                    {"message": {"content": "Stopped."}, "finish_reason": "stop"}
                ]
            }
        tool = {
            "id": f"tool{len(sent)}",
            "type": "function",
            "function": {"name": "project_run", "arguments": {"command": command}},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}
            ]
        }

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session(
        "Fix it and commit your changes.",
        transport=send,
        model="fixture",
        effort="high",
        prefix=[],
        context_window=1048576,
        max_output_tokens=393216,
        external_limits=True,
    )
    assert received == list(plan)[: 9 if nested else 96]
    assert len(sent) == (10 if nested else 98)
    assert result["stop"] == ("no_progress" if nested else "answer")
