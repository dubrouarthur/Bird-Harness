"""Use the first displayed match in a real read/edit pair. No network or provider."""
import pytest

from birds import standalone as cli
from birds.canvas import work_evidence, work_focus
from birds.harness import guard


@pytest.mark.parametrize("separator", ["\v", "\f", "\r", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"])
@pytest.mark.parametrize("eol", ["\n", "\r\n"])
def test_line_from_view_selects_the_right_duplicate(tmp_path, monkeypatch, separator, eol):
    monkeypatch.chdir(tmp_path)
    f = tmp_path / "source.py"
    header = "# form" + separator + "feed"
    old = "value = 1"
    new = "value = 2"
    source = eol.join([header, old, old, ""])
    f.write_bytes(source.encode())
    client = cli.Project([], [])
    shown = client.execute("project_read", {"path": f.name})
    assert shown.splitlines()[0] == "Total lines: 3"
    assert "[separator escaped]" in shown and separator not in shown
    line = int(next(row.split(":")[0] for row in shown.splitlines() if row.endswith(old)))
    assert line == 2
    assert client.execute("project_read", {"path": f.name, "start": line, "to_line": line}).splitlines()[1] == "2: " + old
    client.execute("project_edit", {"path": f.name, "edits": [{"old": old, "new": new, "line": line}]})
    assert f.read_bytes() == source.replace(old, new, 1).encode()


def test_no_false_duplicate_from_escaped_view(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f = tmp_path / "sample.js"
    f.write_text("x\u2028y\n" + "let x = 1;\n"*70)
    args = {"path": f.name}
    body = cli.Project([], []).execute("project_read", args)
    prefix = guard.wrap_untrusted("", "en")
    assert len(body) > 320 and "[separator escaped]" in body
    assert work_focus.read_window(1, args, "revision", prefix + body, prefix) is None
    assert work_evidence.native_window({}, args, body) is None


@pytest.mark.parametrize("raw,total", [(b"", 0), (b"\n", 1), (b"a\r\nb\n\n", 3), (b"a\rb\r", 1)])
def test_exact_lf_count_without_phantom_eof(tmp_path, monkeypatch, raw, total):
    monkeypatch.chdir(tmp_path)
    f = tmp_path / "text"
    f.write_bytes(raw)
    text = cli.Project([], []).execute("project_read", {"path": f.name})
    assert text.splitlines()[0] == f"Total lines: {total}"
    assert len(text.splitlines()) == total + 1
    assert f.read_bytes() == raw
