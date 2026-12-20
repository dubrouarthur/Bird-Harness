"""Loss of an append receipt in a real disposable worker. No provider calls."""
import json
import subprocess
from pathlib import Path

import pytest
from birds import standalone as cli
from birds.harness.guard import ToolError

WRITE = {"path": "fixture", "append": True, "content": "addition\n"}


def lose_receipt(monkeypatch, *, applied, failure="empty"):
    original = subprocess.run
    writes = []

    def send(*args, **kwargs):
        name, fields = json.loads(kwargs["input"])
        if name != "project_write":
            return original(*args, **kwargs)
        writes.append(fields)
        if len(writes) > 1:
            return original(*args, **kwargs)
        if applied:
            assert original(*args, **kwargs).returncode == 0
        if failure == "timeout":
            raise subprocess.TimeoutExpired("synthetic", 1)
        return subprocess.CompletedProcess(args, 0, stdout={"empty": "", "partial": '{"head":"abc"}',
                                                           "invalid": "[]"}[failure])

    monkeypatch.setattr(cli.subprocess, "run", send)
    return writes


@pytest.mark.parametrize("cut", [True, False])
@pytest.mark.parametrize("applied", [True, False])
@pytest.mark.parametrize("existing", [True, False])
def test_one_effect_for_two_proposals(tmp_path, monkeypatch, applied, cut, existing):
    monkeypatch.chdir(tmp_path)
    path = Path("fixture")
    before = "addition\n" if existing else ""
    if existing:
        path.write_text(before)  # Suffix equality is not evidence that the first append landed.
    writes = lose_receipt(monkeypatch, applied=applied)
    append = {"message": {"tool_calls": [{"function": {"name": "project_write", "arguments": WRITE}}]},
              "finish_reason": "tool_calls"}
    script = [append] + ([{"message": {}, "finish_reason": "length"}] if cut else []) + [append]

    def transport(payload, timeout):
        assert "_append_version" not in json.dumps(payload)
        done = {"message": {"content": "Done."}, "finish_reason": "stop"}
        return {"choices": [script.pop(0) if script else done]}

    result = cli.session("Append the line once.", model="fixture", effort="high", prefix=[], transport=transport)
    assert result["stop"] == "answer"
    assert path.read_text() == before + WRITE["content"]
    assert len(writes) == (1 if applied else 2)
    assert ("Append unverified" in result["outstanding"]) is applied


@pytest.mark.parametrize("failure", ["empty", "partial", "invalid", "timeout"])
def test_require_fresh_tail_before_deliberate_repeat(tmp_path, monkeypatch, failure):
    monkeypatch.chdir(tmp_path)
    Path("fixture").write_text("first\n")
    Path("unrelated").write_text("different\n")
    p = cli.Project([], [])
    writes = lose_receipt(monkeypatch, applied=True, failure=failure)
    with pytest.raises(ToolError, match="receipt missing"):
        p.execute("project_write", WRITE)
    p.execute("project_read", {"path": "unrelated"})
    p.execute("project_read", {"path": "fixture", "to_line": 1})
    p.execute("project_read", {"path": "fixture", "start": 80})
    for spelling in ("./fixture", str(tmp_path / "fixture")):
        with pytest.raises(ToolError, match="Append skipped"):
            p.execute("project_write", dict(WRITE, path=spelling))
    assert p.state["made"] == []
    assert len(writes) == 1
    assert "addition" in p.execute("project_read", {"path": "fixture", "start": 2})
    p.execute("project_write", WRITE)
    assert len(writes) == 2 and not p._pending_appends
    assert Path("fixture").read_text() == "first\naddition\naddition\n"


def test_intervening_writer_after_read_and_before_save(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p = cli.Project([], [])
    writes = lose_receipt(monkeypatch, applied=True)
    with pytest.raises(ToolError):
        p.execute("project_write", WRITE)
    p.execute("project_read", {"path": "fixture"})
    Path("fixture").write_text("external\n")
    with pytest.raises(ToolError, match="Append skipped"):
        p.execute("project_write", WRITE)
    assert len(writes) == 1
    p.execute("project_read", {"path": "fixture"})
    dispatch = p._dispatch

    def change(name, args):
        if name == "project_write":
            Path("fixture").write_text("external again\n")
        return dispatch(name, args)

    monkeypatch.setattr(p, "_dispatch", change)
    with pytest.raises(ToolError, match="file changed"):
        p.execute("project_write", WRITE)
    assert Path("fixture").read_text() == "external again\n"


def test_no_new_journal_or_private_data_in_pending_state(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p = cli.Project([], [])
    private = {"path": "private-file-8877", "append": True, "content": "private-content-4433"}
    lose_receipt(monkeypatch, applied=False)
    with pytest.raises(ToolError) as err:
        p.execute("project_write", private)
    assert len(p._pending_appends) == 1
    assert "private" not in repr(p._pending_appends) + str(err.value)
    assert "_guard_append" not in json.dumps(p.records)
    assert "_append_version" not in json.dumps(p.records)
    assert list(tmp_path.iterdir()) == []


def test_acknowledged_repetitions_still_permitted(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p = cli.Project([], [])
    p.execute("project_write", WRITE)
    p.execute("project_write", WRITE)
    assert Path("fixture").read_text() == "addition\naddition\n"
    assert not p._pending_appends
