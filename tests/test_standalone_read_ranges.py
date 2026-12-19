"""Offline ranged reads in the real CLI worker and the project loop."""

import json

import pytest

from birds import standalone
from birds.canvas import work
from birds.harness.guard import ToolError

PATH = "données Été/案 📄.txt"


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "workspace"
    root.mkdir()
    monkeypatch.chdir(root)
    source = root / PATH
    source.parent.mkdir()
    source.write_bytes("é\r\n東京 🪶\r\n\r\nfin".encode())
    return standalone.Project([], []), source


def read(client, **args):
    return client.execute("project_read", {"path": PATH, **args})


def test_unicode_crlf_and_omitted_bounds(project):
    client, path = project
    before = path.read_bytes()
    text = read(client, start=2, to_line=3)
    assert text.splitlines()[1:3] == ["2: 東京 🪶", "3: "]
    assert "Next page" not in text and "start=4" in text
    assert "1: é" not in text and "fin" not in text
    assert read(client, to_line=1).splitlines()[1] == "1: é"
    assert read(client, start=4, to_line=400).endswith("4: fin")
    assert read(client) == "Total lines: 4\n1: é\n2: 東京 🪶\n3: \n4: fin"
    assert path.read_bytes() == before


def test_empty_and_past_end_do_not_claim_rows(project):
    client, path = project
    assert "past the end" in read(client, start=5, to_line=12)
    path.write_text("")
    text = read(client, to_line=1)
    assert "Total lines: 0" in text and "Next page" not in text and "1:" not in text


@pytest.mark.parametrize("start,last", [(0, 3), (2, 1), (-1, 3), (True, 1), (2.5, 3), (1, "2"), (1, True), (1, None)])
def test_bad_range_is_closed(project, start, last):
    client, _ = project
    with pytest.raises(ToolError, match="positive integer"):
        read(client, start=start, to_line=last)


@pytest.mark.parametrize("kind", ["missing", "parent", "symlink", "oversize", "invalid_utf8"])
def test_range_keeps_file_and_path_checks(project, kind):
    client, path = project
    external = path.parents[2] / "outside.txt"
    external.write_text("external fixture")
    if kind == "symlink":
        path.unlink()
        path.symlink_to(external)
    elif kind == "missing":
        path.unlink()
    elif kind == "oversize":
        path.write_bytes(b"f" * 1_000_001)
    elif kind == "invalid_utf8":
        path.write_bytes(b"line\n\xff")
    with pytest.raises(ToolError):
        client.execute("project_read", {"path": "../outside.txt" if kind == "parent" else PATH, "to_line": 1})
    assert "external fixture" not in str(client.records)


@pytest.mark.parametrize("width", [1, 160, 2500])
def test_bounded_page_resumes_at_first_missing_line_only(project, width):
    client, path = project
    path.write_text(("頁" * width + "\n") * (410 if width < 1000 else 31))
    n = 7
    end = 219 if width < 1000 else 21
    while n <= end:
        text = read(client, start=n, to_line=end)
        assert len(text) <= 14000
        rows = text.splitlines()[1:]
        marker = rows.pop()
        assert rows
        for line in rows:
            assert line == f"{n}: " + "頁" * width
            n += 1
        if n <= end:
            assert marker == f"Next page: project_read start={n} to_line={end}"
        else:
            assert n == end + 1 and marker == f"Range complete. To read on: project_read start={n}"


def test_clipped_long_line_warns_and_keeps_final_bound(project):
    client, path = project
    path.write_text("prefix\n" + "é" * 20000 + "\nunique\nrest")
    out = read(client, start=2, to_line=3)
    assert len(out) <= 14000 and "[line clipped" in out
    assert out.endswith("Next page: project_read start=3 to_line=3")
    assert "rest" not in read(client, start=3, to_line=3)


def test_progress_tracks_the_requested_endpoint():
    def target(**args):
        return work._target("project_read", {"path": PATH, **args})

    assert target(start=11, to_line=12) == target(from_line=11, to_line=12)
    assert target(to_line=9) == target(start=1, to_line=9) == target(from_line=1, to_line=9)
    assert target(start=11, to_line=13) != target(start=11, to_line=12) != target(start=11)
    assert target() == target(start=1)


@pytest.mark.parametrize("compact", [False, True])
def test_clipped_wide_request_never_erases_unseen_narrow_range(project, monkeypatch, compact):
    _, path = project
    path.write_text("".join(f"row-{i:03d} " + "x" * 64 + "\n" for i in range(1, 401)))
    if compact:
        monkeypatch.setattr(work, "EARLY_COMPACT_TOKENS", 100)
    ranges = [(i, i + 5) for i in (1, 10, 20, 30, 40)] if compact else []
    ranges += [(350, 352), (1, 360)]
    requests = []

    def send(payload, timeout):
        requests.append(payload)
        if len(requests) > len(ranges):
            return {"choices": [{"message": {"content": "Reviewed."}, "finish_reason": "stop"}]}
        a, b = ranges[len(requests) - 1]
        args = {"path": PATH, "start": a, "to_line": b}
        native = {"function": {"name": "project_read", "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [native]}, "finish_reason": "tool_calls"}]}

    result = standalone.session("Inspect the specified lines.", model="fixture", effort="high", prefix=[], transport=send)
    assert result["stop"] == "answer" and len(requests) == len(ranges) + 1
    final = json.dumps(requests[-1]["messages"])
    assert "row-350" in final and "row-352" in final and "row-351" in final and "row-001" in final
    assert "row-353" not in final and "Next page: project_read" in final
    assert (work.CLEARED in final) == compact
