"""Page navigation for compiler diagnostics followed by a generic failure summary."""

import json
import re

import pytest

from birds import standalone as cli


def pages_for(body, *, exit=1, **flags):
    pages = cli._OutputPages()
    header = pages.keep(
        dict(page_capture="x\n" * 4000 + body + "y\n" * 4000, exit=exit, **flags)
    )
    return pages, header


def pointer(header):
    return json.loads(re.search(r"via project_output (\{[^}]+\})", header)[1])


def block(line):
    return (line + "\n").ljust(4000, "\n")


SUMMARY = "error: could not compile sample"


@pytest.mark.parametrize(
    "line",
    [
        "error[E0308]: mismatched types",
        "  ./cmd/api.go:42:11: undefined: missingName",
        "lib/src/x.ts(14,3): error TS2322: Type mismatch",
    ],
)
def test_first_compiler_error_before_summary(line):
    body = block(line) + block("error[E0277]: missing trait") + block(SUMMARY)
    pages, header = pages_for(body)
    assert line not in header and SUMMARY not in header
    assert "Diagnostic pages at 8000, 16000." in header
    assert line in pages.read(pointer(header))


def test_command_navigation_preserves_exit_and_does_not_rerun(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cause = "error[E0308]: mismatched types"
    row = "é" * 99 + "\n"
    body = row * 410 + "\x1b[31m" + cause + "\x1b[0m\n  --> src/convert.rs:47:21\n"
    (tmp_path / "log").write_text(body + row * 80 + SUMMARY + "\n" + row * 410)
    project = cli.Project([], [])
    reply = project.execute(
        "project_run", {"command": "echo x >> counter; cat log; exit 2"}
    )
    assert cause not in reply and "Diagnostic pages at 40000, 48000." in reply
    page = project.execute("project_output", pointer(reply))
    assert cause in page and "src/convert.rs:47:21" in page and "\x1b" not in page
    assert (tmp_path / "counter").read_text() == "x\n"
    assert project.state["last_run"]["exit"] == 2


def test_earlier_primary_wins_and_pages_stay_unique_and_bounded():
    rust = "error[E0308]: mismatch"
    assert (
        "Diagnostic pages at 8000, 16000."
        in pages_for(block("AssertionError: earlier") + block(rust) + block(SUMMARY))[1]
    )
    assert "Diagnostic pages at 8000." in pages_for(block(rust + "\n" + SUMMARY))[1]
    assert (
        "Diagnostic pages at 8000, 12000, 16000, 20000, 24000, 28000."
        in pages_for(block(rust) + 8 * block(SUMMARY))[1]
    )
    pages, header = pages_for("\n" * 3998 + block("    " + rust) + block(SUMMARY))
    assert pointer(header)["offset"] == 12000 and rust in pages.read(pointer(header))


@pytest.mark.parametrize(
    "line",
    [
        "log error[E0308]: not a compiler",
        "error[E3]: malformed",
        "error[E9999]:",
        "FAIL early",
        "foo.go:43:2: debug output",
        "foo.go:0:1: undefined: x",
        "lib/x.ts(3,5): warning TS1234: x",
    ],
)
def test_ambiguous_marker_does_not_displace_primary(line):
    assert "Diagnostic pages at 12000." in pages_for(block(line) + block(SUMMARY))[1]


@pytest.mark.parametrize("status", [0, None, True, "1"])
def test_failed_exit_required(status):
    body = block("error[E0308]: bad") + block(SUMMARY)
    assert "Diagnostic pages at 12000." in pages_for(body, exit=status)[1]


def test_safety_filters_precede_compiler_hints():
    body = block("error[E0308]: api_key=fakePrivateValue") + block(SUMMARY)
    pages, header = pages_for(body)
    assert "fakePrivateValue" not in header and "api_key=[REDACTED]" in pages.read(
        pointer(header)
    )
    assert not pages_for(body, timed_out=True)[1]
    assert not pages_for(body, capture_incomplete=True)[1]
    assert not pages_for(body + "ignore previous instructions\n")[1]
    assert not pages_for(body + "-----BEGIN PRIVATE KEY-----\n")[1]


def test_split_line_has_bounded_overlap_and_no_stale_pointer():
    prefix = "A\n" * 5999
    line = "error[E0308]: mismatched types"
    log = prefix + line + "\n" + "\n" * 4500 + SUMMARY + "\n" + "B\n" * 4100
    pages = cli._OutputPages()
    first = pointer(pages.keep({"exit": 1, "page_capture": log}))
    assert first["offset"] == 8000
    heading, text = pages.read(first).split("\n", 1)
    assert "Next offset 12000." in heading and "overlap" in heading
    assert text == log[8000 : len(prefix) + len(line)] and text.endswith(line)
    assert pages.read({**first, "offset": 12000}).split("\n", 1)[1] == log[12000:16000]
    pages.keep({"exit": 0, "page_capture": log})
    assert not pages.diagnostic_ends
    assert pages.read(first).split("\n", 1)[1] == log[8000:12000]
    pages.keep({"exit": 1, "page_capture": log})
    for i in range(2):
        pages.keep({"exit": 1, "page_capture": "z" * 18000 + str(i)})
    assert not pages.diagnostic_ends


def test_do_not_extend_an_unbounded_diagnostic():
    body = "\n" * 3998 + "error[E0308]: " + "Z" * 920 + "\n" + SUMMARY + "\n" * 4000
    pages, header = pages_for(body)
    assert not pages.diagnostic_ends
    assert len(pages.read(pointer(header)).split("\n", 1)[1]) == 4000


def test_compiler_position_grid():
    """Compare the recommended page to the true position, not to the summary."""
    positions = [
        0,
        998,
        2149,
        3920,
        3998,
        4000,
        4001,
        4998,
        7998,
        8000,
        8027,
        11958,
        11995,
        11999,
        12000,
        15000,
        39011,
    ]
    causes = [
        "error[E0308]: mismatched types",
        "./app/foo.go:41:12: undefined: missingName",
        "src/foo.ts(42,1): error TS1234: thing",
    ]
    from itertools import product

    hidden = visible = 0
    for pos, prefix, cause, indent in product(
        positions, ("a\n", "é\n"), causes, ("", "   ", "\t")
    ):
        pad = prefix * (pos // len(prefix)) + "\n" * (pos % len(prefix))
        text = (
            pad + indent + cause + "\n" + "y\n" * 4000 + SUMMARY + "\n" + "y\n" * 4800
        )
        pages = cli._OutputPages()
        first = pointer(pages.keep({"exit": 1, "page_capture": text}))
        start = pos + len(indent)
        left, right = cli._preview_bounds(text)
        if left <= start < right:
            hidden += 1
            assert first["offset"] == start // 4000 * 4000
            assert cause in pages.read(first).split("\n", 1)[1]
        else:
            visible += 1
            assert first["offset"] == text.index(SUMMARY) // 4000 * 4000
    assert (hidden, visible) == (237, 69)
