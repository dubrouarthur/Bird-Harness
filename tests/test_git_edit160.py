"""Use the real local worker on isolated files. No provider or Git command."""

import pytest

from birds import standalone
from birds.harness.guard import ToolError


@pytest.fixture
def editor(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    project = standalone.Project([], [])
    project.terminal_delivery = lambda head: pytest.fail("unexpected Git operation")
    return project, tmp_path / "routes.py"


def save(project, *edits):
    return project.execute("project_edit", {"path": "routes.py", "edits": list(edits)})


def route(key, amount=3):
    return f'routes = {{"{key}": {amount}}}'


@pytest.mark.parametrize(("asked", "actual"), [
    ("a b", "a  b"), ("a b", "a\u00a0b"), ("a-b", "a–b"), ("a...", "a…"),
])
@pytest.mark.parametrize("stale", [False, True])
def test_similar_keys_are_hints_only_and_reject_the_whole_transaction(editor, asked, actual, stale):
    project, path = editor
    header = "version = 1"
    if stale:
        path.write_text(f"{header}\n{route(asked)}\n")
        project.execute("project_read", {"path": path.name})
    before = f"{header}\n{route(actual)}\n# private neighbor\n".encode()
    path.write_bytes(before)
    project.records.clear()
    with pytest.raises(ToolError, match=r"edit 2: .*Inspect lines 2-2 via project_read") as exc:
        save(project, {"old": header, "new": "version = 2"},
             {"old": route(asked), "new": route(asked, 4)})
    assert path.read_bytes() == before and not project.state["made"]
    assert not project.saved_blobs
    assert "private neighbor" not in str(exc.value) + str(project.records)
    assert actual not in str(exc.value)
    project.execute("project_read", {"path": path.name})
    save(project, {"old": route(actual), "new": route(actual, 4)})
    assert path.read_bytes() == before.replace(b": 3}", b": 4}")


def test_repeated_literal_needs_explicit_selection_even_with_one_whole_line(editor):
    project, path = editor
    original = b"ready()\r\nif enabled: ready()\n"
    path.write_bytes(original)
    change = {"old": "ready()", "new": "start()"}
    with pytest.raises(ToolError, match="matches 2 times"):
        save(project, change)
    assert path.read_bytes() == original
    save(project, dict(change, line=2))
    assert path.read_bytes() == b"ready()\r\nif enabled: start()\n"


def test_unrelated_change_keeps_unique_literal_with_mixed_line_endings_editable(editor):
    project, path = editor
    path.write_bytes(b"a = 1\r\nb = 2\n")
    project.execute("project_read", {"path": path.name})
    path.write_bytes(b"# external\na = 1\r\nb = 2\n")
    save(project, {"old": "a = 1\nb = 2", "new": "a = 2\nb = 1"})
    assert path.read_bytes() == b"# external\na = 2\r\nb = 1\n"


def test_legacy_client_retains_spacing_fallback(editor):
    strict, path = editor
    path.write_text("    a = 1\n    b = 2\n")
    change = {"old": "a = 1\nb = 2", "new": "a = 3\nb = 4"}
    with pytest.raises(ToolError, match="No edits applied"):
        save(strict, change)
    save(standalone.Project([], []), change)
    assert path.read_text() == "    a = 3\n    b = 4\n"
