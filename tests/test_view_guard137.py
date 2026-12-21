"""Use real dispatches to check candidate selection and stale observations."""
import hashlib
from pathlib import Path

import pytest

from birds import standalone
from birds.harness.guard import ToolError


@pytest.fixture
def editor(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return standalone.Project([], [])


def edit(client, old="call()", new="changed()", line=4, path="sample"):
    patch = {"old": old, "new": new}
    if line:
        patch["line"] = line
    return client.execute("project_edit", {"path": path, "edits": [patch]})


@pytest.mark.parametrize("source", ["x x x \nx x\n", "x x x \nx x\t\n", "x x x \nx x\r\n"])
def test_spacing_fallback_must_not_jump_to_an_unmatched_line(editor, source):
    p = Path("sample")
    p.write_bytes(source.encode())
    with pytest.raises(ToolError, match="matches 2 times"):
        edit(editor, "x x ", "changed", line=None)
    assert p.read_bytes() == source.encode() and not editor.state["made"]


def test_unique_whole_line_remains_an_exact_candidate(editor):
    p = Path("sample")
    p.write_bytes(b"x x x \nx x \n")
    edit(editor, "x x ", "changed", line=None)
    assert p.read_bytes() == b"x x x \nchanged\n"


BEFORE = b"header\ncall()\nmiddle\ncall()\n"
SHIFT = b"new\nrows\n" + BEFORE


@pytest.mark.parametrize("alias", ["sample", "./sample", "link", "full"])
@pytest.mark.parametrize("partial", [False, True])
def test_stale_read_must_not_change_a_different_occurrence(editor, alias, partial):
    p = Path("sample")
    p.write_bytes(BEFORE)
    if alias == "link":
        Path("link").symlink_to(p)
    if alias == "full":
        alias = str(p.resolve())
    view = editor.execute("project_read", {"path": alias, **({"start": 4, "to_line": 4} if partial else {})})
    assert "4: call()" in view
    p.write_bytes(SHIFT)
    for _ in range(2):
        with pytest.raises(ToolError, match="changed since project_read"):
            edit(editor)
        assert not editor.state["made"] and p.read_bytes() == SHIFT
    assert editor.state["head"] == editor.rpc("head", {})["head"]
    assert "6: call()" in editor.execute("project_read", {"path": "sample"})
    edit(editor, line=6)
    assert p.read_bytes() == SHIFT.removesuffix(b"call()\n") + b"changed()\n"
    for source in (BEFORE, SHIFT):
        assert hashlib.sha256(source).hexdigest() not in str(editor.records)


def test_one_stale_line_blocks_the_whole_batch(editor):
    p = Path("sample")
    p.write_bytes(BEFORE)
    editor.execute("project_read", {"path": "sample"})
    p.write_bytes(SHIFT)
    with pytest.raises(ToolError, match="changed since project_read"):
        editor.execute("project_edit", {"path": "./sample", "edits": [
            {"old": "middle", "new": "not allowed"},
            {"old": "call()", "new": "changed()", "line": 4},
        ]})
    assert p.read_bytes() == SHIFT and not editor.state["made"]


def test_unrelated_change_and_reverted_bytes_do_not_block(editor):
    p = Path("sample")
    p.write_bytes(BEFORE)
    editor.execute("project_read", {"path": "sample"})
    Path("other").write_bytes(SHIFT)
    p.write_bytes(SHIFT)
    p.write_bytes(BEFORE)
    edit(editor)
    assert p.read_bytes() == BEFORE.removesuffix(b"call()\n") + b"changed()\n"


def test_unique_literal_edit_without_line_is_still_allowed(editor):
    p = Path("sample")
    p.write_bytes(BEFORE)
    editor.execute("project_read", {"path": "sample"})
    p.write_bytes(SHIFT)
    edit(editor, "middle", "changed", line=None)
    assert p.read_bytes() == SHIFT.replace(b"middle", b"changed")


def test_prior_write_is_not_a_new_numbered_view(editor):
    p = Path("sample")
    p.write_bytes(BEFORE)
    editor.execute("project_read", {"path": "sample"})
    editor.execute("project_write", {"path": "sample", "content": SHIFT.decode()})
    with pytest.raises(ToolError, match="changed since project_read"):
        edit(editor)
    assert p.read_bytes() == SHIFT
    assert len(editor.state["made"]) == 1


def test_independent_clients_do_not_share_views(editor):
    p = Path("sample")
    p.write_bytes(BEFORE)
    editor.execute("project_read", {"path": "sample"})
    p.write_bytes(SHIFT)
    fresh = standalone.Project([], [])
    edit(fresh, line=6)
    assert p.read_bytes() == SHIFT.removesuffix(b"call()\n") + b"changed()\n"


def test_read_observes_an_external_change_without_claiming_authorship(editor):
    initial = editor.state["head"]
    Path("sample").write_bytes(BEFORE)
    editor.execute("project_read", {"path": "sample"})
    assert editor.state["head"] != initial
    assert editor.state["head"] == editor.rpc("head", {})["head"]
    assert not editor.state["made"]


def test_every_combination_of_line_endings_keeps_physical_boundaries():
    from itertools import product

    from birds.canvas import exactedit

    rows = ["prefix", "a()", "b()", "between", "a()", "b()"]
    for endings in product(["\n", "\r\n"], repeat=len(rows)):
        source = "".join(x + y for x, y in zip(rows, endings, strict=True))
        for first in (1, 4):
            for line in (first + 1, first + 2):
                for req in ("\n", "\r\n"):
                    change = {"old": "a()" + req + "b()", "new": "a(2)" + req + "b(2)", "line": line}
                    result = exactedit.apply(source, [change], preserve_endings=True)
                    expected = rows.copy()
                    expected[first:first + 2] = ["a(2)", "b(2)"]
                    assert result.text == "".join(x + y for x, y in zip(expected, endings, strict=True))
        with pytest.raises(exactedit.EditError, match="matches 2 times"):
            exactedit.apply(source, [{"old": "a()\nb()", "new": "a(2)\nb(2)"}], preserve_endings=True)
