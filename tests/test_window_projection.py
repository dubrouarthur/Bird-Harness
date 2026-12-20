"""Only the model input loses duplicated rows. Both receipts remain authoritative."""

from copy import deepcopy

import pytest

from birds.canvas import work_focus as wf
from birds.harness import guard


def build(
    first,
    stop,
    *,
    path="example.py",
    lang="en",
    revision="h",
    offset=1,
    altered=False,
    command=None,
    delta=None,
    cut=False,
    warning=False,
):
    cmd = command or f"sed -n '{first},{stop}p' {path}"
    prefix = guard.wrap_untrusted("", lang)
    data = [
        f"def func_{i}(): return {7 * i}  # synthetic line {i}\n"
        for i in range(first, stop + 1)
    ]
    if altered:
        data[4] = "changed\n"
    if warning:
        data[2] = "Warning: check line 2\n"
    text = prefix + "exit 0\n" + "".join(data)
    if cut:
        text = text.rstrip()
    receipt = {
        "head": revision,
        "complete": True,
        "exit": 0,
        "ok": True,
        "command": cmd,
    }
    receipt.update(delta or {})
    key = wf.remember_window(offset, {"command": cmd}, revision, receipt, text, prefix)
    rows = [
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "local",
                    "function": {"name": "project_run", "arguments": {"command": cmd}},
                }
            ],
        },
        {"role": "tool", "content": text},
    ]
    return rows, key


@pytest.mark.parametrize("lang", ["fr", "en"])
@pytest.mark.parametrize(
    "command",
    [
        "head -n 25 example.py | tail -n +6",
        "tail -n +6 example.py | head -n 20",
        "sed -n '6,25p' example.py",
    ],
)
def test_lossless_projection(lang, command):
    a, k = build(1, 20, lang=lang)
    b, l = build(6, 25, offset=3, command=command, lang=lang)
    rows = a + b
    before = deepcopy(rows)
    view = wf.project_windows(rows, [k, l])
    assert rows == before
    assert len(view) == len(rows) and view[0] == rows[0] and view[2:] == rows[2:]
    assert view[1]["content"].startswith(guard.wrap_untrusted("exit 0\n", lang))
    assert "15 identical lines" in view[1]["content"]
    assert "func_5()" in view[1]["content"] and "func_6()" not in view[1]["content"]
    for i in range(1, 26):
        assert sum(f"func_{i}()" in row["content"] for row in view[1::2]) == 1
    assert "example.py" not in repr(k)
    assert wf.project_windows(view, [k, l]) == view


@pytest.mark.parametrize(
    "delta",
    [
        {"timed_out": True},
        {"background": True},
        {"unverified": True},
        {"changed_during_run": True},
        {"failed_checks": "fail"},
        {"ok": False},
        {"complete": False},
        {"exit": 1},
        {"head": "other"},
        {"suite_issue": "bad"},
    ],
)
def test_bad_receipts(delta):
    assert build(1, 20, delta=delta)[1] is None


@pytest.mark.parametrize(
    "options",
    [
        {"cut": True},
        {"warning": True},
        {"command": "pytest test.py"},
        {"command": "cat example.py | something"},
        {"command": "grep -n word example.py"},
    ],
)
def test_exclude_diagnostics_and_non_literals(options):
    assert build(1, 20, **options)[1] is None


@pytest.mark.parametrize(
    "mode",
    [
        "change",
        "file",
        "revision",
        "moved",
        "user",
        "pruned",
        "id",
        "batch",
        "wrong_role",
        "images",
        "malformed",
    ],
)
def test_preserve_boundaries(mode):
    a, k = build(1, 20)
    b, l = build(
        6,
        25,
        offset=3,
        altered=mode == "change",
        path="other.py" if mode == "file" else "example.py",
        revision="h2" if mode == "revision" else "h",
    )
    if mode == "user":
        b[0]["role"] = "user"
    if mode == "pruned":
        b[1]["content"] = "[cleared]"
    if mode == "id":
        a[1]["tool_call_id"] = "other"
    if mode == "batch":
        b[0]["tool_calls"] *= 2
    if mode == "wrong_role":
        b[1]["role"] = "user"
    if mode == "images":
        a[1]["images"] = ["present"]
    if mode == "malformed":
        b[0]["tool_calls"][0]["function"] = "project_run"
    rows = a + ([{"role": "user", "content": "new"}] if mode == "moved" else []) + b
    assert wf.project_windows(rows, [k, l]) is rows
