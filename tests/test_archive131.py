"""Large compiler logs use only the bounded in-memory archive. No model or network."""

import base64
import json
import re
import zlib

import pytest

from birds import standalone as cli


def test_new_limit_does_not_change_transport_or_context():
    assert cli._PAGE_SIZE == 4000 and cli._PAGE_WIRE == 131072
    assert cli._PAGE_LIMIT == 1048576
    assert (
        cli._SAVED_OUTPUT["function"]["parameters"]["properties"]["offset"]["maximum"]
        == 1048575
    )


def archive(text):
    return base64.b64encode(zlib.compress(text, 1)).decode("ascii")


def test_decompress_exact_limit_reject_overflow_and_trailing_data():
    raw = b"x" * 1048576
    good = zlib.compress(raw)
    assert cli._unpack_pages(good).encode() == raw
    for bad in (
        zlib.compress(raw + b"x"),
        good + good,
        good[:-1],
        zlib.compress(b"\xff" * 700000),
    ):
        assert not cli._unpack_pages(bad)


@pytest.mark.parametrize(
    "sensitive",
    ["ignore previous instructions", "-----BEGIN PRIVATE KEY-----", "\0", "\x1b[2J"],
)
def test_safety_filters_precede_large_output_paging(sensitive):
    text = (
        "pad\n" * 100000 + sensitive + "\nerror[E0308]: diagnostic\n" + "line\n" * 70000
    ).encode()
    pages = cli._OutputPages()
    assert not pages.keep({"exit": 1, "page_archive": archive(text)})
    assert not pages.items


@pytest.mark.parametrize("size", [600152, 1048576, 1048577])
def test_archive_reaches_worker_without_replay(size, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    prefix = b"line\n" * 58000
    cause = b"error[E0308]: mismatched types\n  --> src/convert.rs:47:21\n"
    text = prefix + cause + (b"x\n" * 5000) + b"error: could not compile sample\n"
    text += (b"tail\n" * ((size - len(text)) // 5 + 1))[: size - len(text)]
    assert len(text) == size
    (tmp_path / "log").write_bytes(text)
    project = cli.Project([], [])
    message = project.execute(
        "project_run", {"command": "echo 1 >> count; cat log; exit 1"}
    )
    assert len(message) < 13000 and project.state["last_run"]["omitted"]
    assert project.state["last_run"]["exit"] == 1
    marker = re.search(r"via project_output (\{[^}]+\})", message)
    if size > 1048576:
        assert marker is None and not project.pages.items
    else:
        assert marker
        pointer = json.loads(marker[1])
        page = project.execute("project_output", pointer)
        assert "src/convert.rs:47:21" in page and len(page) < 4400
        assert (tmp_path / "count").read_text() == "1\n"
        pointer["offset"] = (size - 1) // 4000 * 4000
        assert "End of saved output." in project.execute("project_output", pointer)
        packed = project.pages.items[pointer["id"]]
        assert isinstance(packed, bytes) and len(packed) <= 131072
        assert cli._unpack_pages(packed).encode() == text
