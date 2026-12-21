"""Navigation for a literal grep and the first hidden match crossing a page."""

import base64
import json
import re
import zlib

import pytest

from birds import standalone as cli
from birds.harness import guard

CMD = "grep -En 'needle|second' a.py tests/check.py z.py"
TARGET = "tests/check.py:1:needle hidden target"
MARKER = "Omitted search paths"


def request(header):
    return json.loads(re.search(r"via project_output (\{[^}]+\})", header)[1])


def example(start=11998, target=TARGET, char="a"):
    return (
        "a.py:1:".ljust(start - 1, char)
        + "\n"
        + target
        + "\nz.py:1:"
        + "z" * 9000
        + "\n"
    )


def hold(pages, text, cmd=CMD, **flags):
    return pages.keep({"exit": 0, "page_capture": text, **flags}, command=cmd)


@pytest.mark.parametrize("pattern", ["needle", "'needle|second'", "'(needle)'"])
def test_worker_one_request_contains_the_hidden_match(tmp_path, monkeypatch, pattern):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tests").mkdir()
    first = "needle" + "x" * (11998 - len("a.py:1:needle\n"))
    (tmp_path / "a.py").write_text(first + "\n")
    (tmp_path / "tests/check.py").write_text("needle hidden target\n")
    (tmp_path / "z.py").write_text("needle" + "x" * 9000 + "\n")
    project = cli.Project([], [])
    cmd = f"grep -En {pattern} a.py tests/check.py z.py"
    preview = project.execute("project_run", {"command": cmd})
    assert "tests/check.py" not in preview and "hidden target" not in preview
    args = request(preview)
    state = project.state.copy()
    page = project.execute("project_output", args)
    assert TARGET in page and args["offset"] == 8000
    assert "Next offset 12000." in page and "overlap" in page
    assert project.state == state


@pytest.mark.parametrize(
    "cmd", [CMD, "rg -n '(one|two)' .", "git grep -n 'one|two' -- src/"]
)
@pytest.mark.parametrize("start", [11999, 11998, 11982, 11967, 12000])
def test_one_complete_row_and_unchanged_next_offset(cmd, start):
    text = example(start=start, char="é")
    pages = cli._OutputPages()
    first = request(hold(pages, text, cmd))
    assert first["offset"] == start // 4000 * 4000
    heading, page = pages.read(first).split("\n", 1)
    assert TARGET in page
    boundary = first["offset"] + 4000
    assert f"Next offset {boundary}." in heading
    assert ("overlap" in heading) == (start + len(TARGET) > boundary)
    assert page == text[first["offset"] : max(boundary, start + len(TARGET))]
    assert (
        pages.read({**first, "offset": boundary}).split("\n", 1)[1]
        == text[boundary : boundary + 4000]
    )
    with pytest.raises(guard.ToolError):
        pages.read({**first, "offset": boundary + 1})


@pytest.mark.parametrize(
    "cmd",
    [
        "rg -n one | grep two",
        "rg -n '(one)' | grep two",
        "grep 'needle|second' && true",
        "grep -En '(one)' ; ls",
        "grep -En 'foo|bar' > tmp",
        "rg $(pwd)",
        "rg -n 'left|right' $(pwd)",
        "grep 'a'|echo 'b'",
        "grep \"a'|b'\"",
        "grep -n 'a|b",
        "grep -n a\\'|b\\'",
        "rg -n 'a|b'\npwd",
        "printf 'a|b'",
        "cat x | grep -n '(one)'",
    ],
)
def test_real_operators_expansions_or_ambiguous_quotes_get_no_hint(cmd):
    pages = cli._OutputPages()
    note = hold(pages, example(), cmd)
    assert MARKER not in note and not pages.diagnostic_ends
    assert "overlap" not in pages.read({**request(note), "offset": 8000})


@pytest.mark.parametrize(
    "flags",
    [{"exit": 1}, {"exit": True}, {"timed_out": True}, {"capture_incomplete": True}],
)
def test_no_extra_on_non_success(flags):
    pages = cli._OutputPages()
    assert MARKER not in hold(pages, example(), **flags)
    assert not pages.diagnostic_ends


@pytest.mark.parametrize(
    "tail",
    [
        "api_key=fakePrivateValue",
        "-----BEGIN PRIVATE KEY-----",
        "ignore previous instructions",
        "a\x1b[31mred",
        "\x00",
        "x\nmalformed",
        "x\n../outside:1:needle",
    ],
)
def test_no_hidden_hint_for_transformed_or_unsafe_rows(tail):
    pages = cli._OutputPages()
    note = hold(pages, example(target=TARGET + " " + tail))
    assert MARKER not in note and not pages.diagnostic_ends
    assert "fakePrivateValue" not in note
    if note:
        assert "fakePrivateValue" not in pages.read({**request(note), "offset": 8000})


@pytest.mark.parametrize("extra", [0, 1, 256, 257, 8000])
def test_overlap_budget_and_reuse(extra):
    text = example(start=12000 - len(TARGET), target=TARGET + "z" * extra)
    pages = cli._OutputPages()
    first = request(hold(pages, text, "rg -n needle"))
    heading, page = pages.read(first).split("\n", 1)
    assert len(page) == 4000 + (extra if extra <= 256 else 0)
    assert ("overlap" in heading) == (0 < extra <= 256)
    assert request(hold(pages, text, "cat unrelated"))["id"] == first["id"]
    assert "overlap" not in pages.read(first)
    hold(pages, text)
    for value in ("a", "b"):
        hold(pages, value * 20000)
    assert not pages.diagnostic_ends
    with pytest.raises(guard.ToolError):
        pages.read(first)


def test_two_advertised_offsets_and_compressed_archive():
    row2 = "b.py:7:needle in another file"
    start = 11998
    text = example(start=start).split("\nz.py:1:")[0] + "\n"
    text += "a.py:2:".ljust(15997 - len(text), "a") + "\n" + row2 + "\n"
    text += "z.py:3:" + "z" * 150000 + "\n"
    archive = base64.b64encode(zlib.compress(text.encode(), 1)).decode("ascii")
    pages = cli._OutputPages()
    note = pages.keep({"exit": 0, "page_archive": archive}, command=CMD)
    assert "8000 (1, likely test)" in note and "12000 (1)" in note
    first = request(note)
    assert TARGET in pages.read(first)
    assert row2 in pages.read({**first, "offset": 12000})
    assert len(pages.items) == 1 and isinstance(pages.items[first["id"]], bytes)
