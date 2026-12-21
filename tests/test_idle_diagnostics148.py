"""Small host refusals must not occupy the diagnostic slots used by soft compaction."""

import pytest

from birds.canvas import work
from birds.harness import guard


def history(refusals):
    rows = [{"role": "user", "content": "Review the process."}]

    def add(text):
        call = {"function": {"name": "project_run", "arguments": {"command": "echo probe"}}}
        rows.append({"role": "assistant", "content": "", "tool_calls": [call]})
        rows.append({"role": "tool", "content": text})

    for i in range(3):
        add(guard.wrap_untrusted("exit 1\n" + "detail\n" * 50 + f"Traceback: diagnostic {i}", "en"))
    for _ in range(work.MICRO_KEEP[0] + 1):
        add("OK")
    for _ in range(refusals):
        add(work.RUNS_REFUSED.format(n=8))
    return rows


@pytest.mark.parametrize("refusals", [0, 1, 2, 8])
def test_short_refusals_do_not_displace_two_real_diagnostics(refusals):
    rows = history(refusals)
    assert work.microcompact(rows, 0, early=True)
    assert rows[2]["content"].endswith(work.CLEARED)
    assert "diagnostic 1" in rows[4]["content"]
    assert "diagnostic 2" in rows[6]["content"]
    assert sum(row["content"] == work.RUNS_REFUSED.format(n=8) for row in rows) == refusals
    assert work.microcompact(rows, 0, early=False)
    assert all(rows[i]["content"].endswith(work.CLEARED) for i in (2, 4, 6))


def test_short_refusals_cannot_override_trusted_failures():
    rows = history(4)
    assert work.microcompact(rows, 0, early=True, failed_results=(rows[2], rows[4]))
    assert "diagnostic 0" in rows[2]["content"] and "diagnostic 1" in rows[4]["content"]
    assert rows[6]["content"].endswith(work.CLEARED)
