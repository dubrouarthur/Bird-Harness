"""Only a page removed by an actual edit may restore idle progress, once."""

import pytest
from test_overlapping_reads import read, simulate

EDIT = ("project_edit", {"path": "example.py", "edits": [{"old": "def sample_7():", "new": "def fresh():"}]})
TEST = ("project_run", {"command": "pytest -q"})
PAGES = [read(i, i + 9) for i in range(11, 111 + 1, 10)]


def test_recover_removed_native_windows_before_proposed_test(monkeypatch):
    prior = [*PAGES, read(1, 10)]
    removed = []

    def observe(n, payload):
        if n == len(prior) + 2:
            removed.extend(m for m in payload["messages"]
                           if m["role"] == "tool" and m["content"].startswith("[superseded:"))

    rep, calls = simulate(monkeypatch, [*prior, EDIT, *PAGES, TEST], hook=observe)
    assert len(removed) == 12 and rep["microcompactions"] == 0
    assert rep["reason"] == "answer" and calls["project_run"] == 1
    assert rep["read_overlaps"] == rep["read_restorations"] == 11
    # The simulator also counts the full read inside project_edit.
    assert calls["project_read"] == 24 and calls["project_write"] == 1


@pytest.mark.parametrize("kind", ["unchanged", "other_path", "narrower", "larger", "already_shown",
                                   "no_commit", "second_write", "failed_edit", "no_change"])
def test_no_restoration_without_a_matching_removed_page(monkeypatch, kind):
    page = read(51, 60)
    before, after = [page, EDIT], [page]
    if kind == "unchanged":
        before = [page, TEST]
    elif kind == "other_path":
        before = [page, (EDIT[0], {**EDIT[1], "path": "another.py"})]
    elif kind == "narrower":
        after = [read(52, 59)]
    elif kind == "larger":
        after = [read(41, 70)]
    elif kind == "already_shown":
        after = [read(41, 70), page]
    elif kind == "second_write":
        before.append(("project_write", {"path": "example.py", "content": "".join(
            f"def sample_{i}(): return {i * 7} # arbitrary text\n" for i in range(1, 101))}))
    elif kind == "failed_edit":
        before = [page, ("project_edit", {"path": "example.py", "edits": [{"old": "missing", "new": "x"}]})]
    elif kind == "no_change":
        before = [page, ("project_edit", {"path": "example.py", "edits": [
            {"old": "def sample_7():", "new": "def sample_7():"}]})]
    result, _ = simulate(monkeypatch, [*before, *after], track=kind != "no_commit")
    assert result["reason"] == "answer" and not result.get("read_restorations")


def test_repeat_after_recovery_still_stops(monkeypatch):
    page = read(51, 60)
    result, calls = simulate(monkeypatch, [page, EDIT, *([page] * 24), TEST])
    assert result["reason"] == "no_progress" and result["stop_detail"] == "idle"
    assert result["read_restorations"] == 1 and calls["project_run"] == 0


def test_recovery_is_bounded_even_if_every_page_matches(monkeypatch):
    pages = [read(i, i + 9) for i in range(11, 211, 10)]
    result, _ = simulate(monkeypatch, [*pages, EDIT, *reversed(pages)])
    assert result["read_restorations"] == 16


def test_page_removed_by_a_read_cannot_be_restored_by_later_edit(monkeypatch):
    page = read(51, 60)
    result, _ = simulate(monkeypatch, [page, read(41, 70), EDIT, page])
    assert result.get("read_overlaps") and not result.get("read_restorations")


@pytest.mark.parametrize("window,stop", [(131072, 1501), (1048576, 1501), (1048576, 4401)])
def test_edit_restoration_requires_a_retained_page(monkeypatch, window, stop):
    page = read(51, 60)
    others = [read(i, i + 135) for i in range(201, stop, 140)]
    removed = []

    def observe(n, payload):
        if n == len(others) + 2:
            removed.extend(m for m in payload["messages"]
                           if m["role"] == "tool" and "old result cleared" in m["content"])

    rep, _ = simulate(monkeypatch, [page, *others, EDIT, page], hook=observe, window=window)
    if window == 1048576 and stop == 1501:
        assert not removed and not rep.get("microcompactions")
        assert rep["read_restorations"] == 1
    else:
        assert removed and rep.get("microcompactions")
        assert not rep.get("read_restorations")
