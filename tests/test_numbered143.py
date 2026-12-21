"""Helper-level controls for plain grep -n and rg -n observations."""

import pytest

from birds.canvas import work_evidence as rules


@pytest.mark.parametrize("reader", ["grep", "rg"])
@pytest.mark.parametrize(
    "flag",
    [None, "capture_incomplete", "checked_tail", "clipped", "omitted", "truncated"],
)
def test_plain_numbered_search_progress_needs_a_complete_receipt(reader, flag):
    cmd = f"{reader} -n subtotal pricing.py"
    receipt = {"head": "same", "ok": True, "complete": True, "exit": 0, "command": cmd}
    if flag:
        receipt[flag] = True
    project, memory = {"head": "same", "last_run": receipt}, {}
    result = "exit 0\n14:    subtotal_e = quantity * price\n15:    return subtotal_e\n"
    assert rules.terminal_source(project, memory, "same", {"command": cmd}, result) is (
        flag is None
    )
    if flag:
        assert not memory
    else:
        cmd = "sed -n '14,15p' ./pricing.py"
        receipt["command"] = cmd
        assert not rules.terminal_source(
            project,
            memory,
            "same",
            {"command": cmd},
            "exit 0\n    subtotal_e = quantity * price\n    return subtotal_e\n",
        )
