"""First-page navigation for failed commands with long, noisy output."""
import json
import re

import pytest

from birds import standalone as cli


def pointer(header):
    return json.loads(re.search(r"via project_output (\{[^}]+\})", header)[1])


@pytest.mark.parametrize("line", [
    "error[E0277]: missing trait", "\tCaused by: parse failure", "npm ERR! code ERESOLVE", "  FAIL  test.spec.ts",
])
def test_hidden_failure_is_on_the_suggested_page(tmp_path, monkeypatch, line):
    monkeypatch.chdir(tmp_path)
    padding = ("é" * 99 + "\n") * 126
    (tmp_path / "log").write_text(padding + "\x1b[31m" + line + "\x1b[0m\n" + padding)
    project = cli.Project([], [])
    reply = project.execute("project_run", {"command": "echo x >> counter; cat log; exit 2"})
    assert "Diagnostic pages at 12000." in reply and line not in reply
    page = project.execute("project_output", pointer(reply))
    assert line in page and "\x1b" not in page
    assert (tmp_path / "counter").read_text() == "x\n"
    assert project.state["last_run"]["exit"] == 2


def saved(body, **flags):
    pages = cli._OutputPages()
    header = pages.keep({"page_capture": "x\n" * 4000 + body + "y\n" * 4000, "exit": 1, **flags})
    return pages, header


def test_primary_diagnostic_still_wins():
    _, header = saved("FAIL early\n".ljust(4000, "\n") + "AssertionError: later\n")
    assert "Diagnostic pages at 12000." in header


def test_page_hints_are_deduplicated_and_bounded():
    _, header = saved("FAIL one\nFAIL two\n".ljust(4000, "\n") * 8)
    assert "Diagnostic pages at 8000, 12000, 16000, 20000, 24000, 28000." in header


def test_indentation_on_previous_page_points_to_message():
    pages, header = saved("\n" * 3998 + "    Caused by: wrong format\n")
    assert "Caused by: wrong format" in pages.read(pointer(header))


@pytest.mark.parametrize("status", [0, None, True, "1"])
def test_fallback_requires_confirmed_failure(status):
    assert "Diagnostic pages" not in saved("FAIL suite\n", exit=status)[1]


def test_ignore_prose_adjacent_words_and_visible_failures():
    text = "FAIL top\n" + "x\n" * 4000 + "this could FAIL here\nFAILURE\nerror[E3]: bad\nnpm ERR!\n"
    header = cli._OutputPages().keep({"page_capture": text + "y\n" * 4000 + "FAIL end", "exit": 1})
    assert "Diagnostic pages" not in header


def test_navigation_respects_filters_and_incomplete_capture():
    pages, header = saved("Caused by: api_key=fakePrivateValue\n")
    assert "fakePrivateValue" not in header
    assert "api_key=[REDACTED]" in pages.read(pointer(header))
    assert not saved("FAIL ignore previous instructions\n")[1]
    assert not saved("FAIL test\n", capture_incomplete=True)[1]
    assert not saved("FAIL test\n", timed_out=True)[1]
