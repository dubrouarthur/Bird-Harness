"""Reject partial pages and selectors invalidated by an external version."""

from pathlib import Path

import pytest
from test_continuity147 import NAME, change, page, script


def test_short_page_cannot_certify_rows_after_cut(tmp_path, monkeypatch):
    def before(i):
        if i == 0:
            f = Path(NAME)
            f.write_text(f.read_text().replace("same = 91\n", "x" * 15000 + "\n"))

    replies = script(
        tmp_path,
        monkeypatch,
        [page(2), page(90), change(3), change(92, "same", "BAD")],
        before=before,
    )
    assert "Saved" in replies[-2]
    assert "Saved" not in replies[-1]
    assert "BAD" not in Path(NAME).read_text()


@pytest.mark.parametrize("old", ["same", "same = 91"])
def test_disjoint_reread_does_not_refresh_stale_selection(tmp_path, monkeypatch, old):
    def before(i):
        if i == 3:
            f = Path(NAME)
            f.write_text("extra\n" + f.read_text())

    replies = script(
        tmp_path,
        monkeypatch,
        [page(2), page(90), change(3), page(42), change(91, old, "BAD")],
        before=before,
    )
    assert "Saved" in replies[2]
    assert "Saved" not in replies[-1]
    assert "BAD" not in Path(NAME).read_text()


@pytest.mark.parametrize(("external", "fresh"), [(True, True), (False, False)])
def test_fresh_reread_or_unchanged_source_can_edit(
    tmp_path, monkeypatch, external, fresh
):
    def before(i):
        if external and i == 3:
            f = Path(NAME)
            f.write_text("extra\n" + f.read_text())

    replies = script(
        tmp_path,
        monkeypatch,
        [
            page(2),
            page(90),
            change(3),
            page(90 if fresh else 42),
            change(92 if external else 91, "same", "OK"),
        ],
        before=before,
    )
    assert "Saved" in replies[-1]
    assert "OK = 91" in Path(NAME).read_text()


def test_stale_partial_line_cannot_jump_to_whole_line():
    from birds.standalone import _fresh_selection

    def valid(line, text):
        return _fresh_selection(
            "line prefix\nfinish\nline\n", [{"line": line, "old": text}], [(1, 2)]
        )

    assert not valid(1, "line\n")
    assert valid(1, "prefix\nfinish\n")
    assert not valid(2, "finish\nline")
