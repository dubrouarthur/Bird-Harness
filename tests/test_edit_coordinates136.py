"""Exercise read-to-edit alignment using real sandbox I/O on short synthetic files."""
import hashlib
import itertools
from pathlib import Path

import pytest

from birds import standalone
from birds.canvas import exactedit
from birds.harness.guard import ToolError


@pytest.fixture
def editor(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return standalone.Project([], [])


def save(editor, *changes):
    return editor.execute("project_edit", {"path": "fixture", "edits": list(changes)})


@pytest.mark.parametrize("direction,selection,request_crlf", list(itertools.product([0, 1], [1, 2, 4, 5], [False, True])))
def test_original_lines_select_the_displayed_identical_block(editor, direction, selection, request_crlf):
    breaks = ["\r\n", "\n"][::1 if direction == 0 else -1]
    blocks = [e.join(["a(é)", "b(ø)"]) for e in breaks]
    path = Path("fixture")
    path.write_bytes(("\nsep\r\n".join(blocks) + "\n").encode())
    view = editor.execute("project_read", {"path": "fixture"})
    assert "1: a(é)\n2: b(ø)\n3: sep\n4: a(é)\n5: b(ø)" in view
    old, new = ("a(é)\nb(ø)", "first()\nsecond()")
    if request_crlf:
        old, new = [s.replace("\n", "\r\n") for s in (old, new)]
    response = save(editor, {"old": old, "new": new, "line": selection})
    index = int(selection > 2)
    blocks[index] = "first()" + breaks[index] + "second()"
    assert path.read_bytes() == ("\nsep\r\n".join(blocks) + "\n").encode()
    assert f"+ {1 + 3 * index}: first()" in response


@pytest.mark.parametrize("selection", [None, 3, 42])
def test_mixed_duplicates_must_not_fall_back_to_one_raw_match(editor, selection):
    path = Path("fixture")
    before = b"abc\r\ndef\nprivate-neighbor\nabc\ndef\n"
    path.write_bytes(before)
    change = {"old": "abc\ndef", "new": "changed"}
    if selection:
        change["line"] = selection
    with pytest.raises(ToolError, match="matches 2 times") as exc:
        save(editor, {"old": "private-neighbor", "new": "new"}, change)
    assert "private-neighbor" not in str(exc.value)
    assert path.read_bytes() == before and not editor.state["made"]


def test_mixed_edits_reorder_and_resize_without_rewriting_other_lines(editor):
    before = "début\r\nx\r\ny\nz\r\nfin\nsuite\r\nlast"
    path = Path("fixture")
    path.write_bytes(before.encode())
    result = save(editor, {"old": "suite\nlast", "new": "okay"},
                  {"old": "x\ny\nz", "new": "un\ndeux\ntrois\nquatre"})
    assert path.read_bytes() == "début\r\nun\r\ndeux\ntrois\r\nquatre\r\nfin\nokay".encode()
    assert "+ 2: un" in result and "+ 7: okay" in result


def test_removing_a_block_leaves_unrelated_endings_and_unterminated_tail(editor):
    path = Path("fixture")
    path.write_bytes(b"prefix\nfoo\r\nbar\r\nbaz\nuntouched\r\nend")
    save(editor, {"old": "foo\nbar\n", "new": ""})
    assert path.read_bytes() == b"prefix\nbaz\nuntouched\r\nend"


def test_mixed_still_rejects_an_external_newline_change(editor, monkeypatch):
    path = Path("fixture")
    before = b"first\nsecond\r\nthird"
    path.write_bytes(before)
    rpc = editor.rpc

    def race(name, args):
        if name == "project_write":
            assert args["expected"] == hashlib.sha256(before).hexdigest()
            path.write_bytes(before.replace(b"\r\n", b"\n"))
        return rpc(name, args)

    monkeypatch.setattr(editor, "rpc", race)
    with pytest.raises(ToolError, match="file changed"):
        save(editor, {"old": "second\nthird", "new": "replacement"})
    assert path.read_bytes() == b"first\nsecond\nthird" and not editor.state["made"]


@pytest.mark.parametrize("eol", [b"\n", b"\r\n"])
@pytest.mark.parametrize("selection", [1, 2, 3, None])
def test_overlapping_lines_have_two_distinct_start_positions(editor, eol, selection):
    path = Path("fixture")
    before = eol.join([b"x()", b"x()", b"x()", b""])
    path.write_bytes(before)
    edit = {"old": "x()\nx()", "new": "y()"}
    if selection:
        edit["line"] = selection
    if selection in (None, 2):
        with pytest.raises(ToolError, match="matches 2 times"):
            save(editor, edit)
        assert path.read_bytes() == before and not editor.state["made"]
        return
    save(editor, edit)
    expected = [b"y()", b"x()"] if selection == 1 else [b"x()", b"y()"]
    assert path.read_bytes() == eol.join([*expected, b""])


@pytest.mark.parametrize("extra", [{}, {"line": 1}, {"replace_all": True}])
def test_inline_overlap_never_guesses(extra):
    with pytest.raises(exactedit.EditError, match="matches 2 times|matches overlap"):
        exactedit.apply("ababa", [{"old": "aba", "new": "!", **extra}])


def test_overlap_count_respects_upper_bound():
    with pytest.raises(exactedit.EditError, match="more than 2000"):
        exactedit.apply("a" * 2100, [{"old": "aa", "new": "b", "line": 1}])
