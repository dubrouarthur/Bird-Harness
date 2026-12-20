"""A saved failure is navigable by character offsets even when the preview counts bytes."""
import json
import re

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules


@pytest.mark.parametrize("fill, count, color", [
    ("x", 125, True), ("x", 1700, True), ("é", 30, False), ("é", 30, True)
])
def test_first_hidden_diagnostic_is_reachable_without_reexecution(tmp_path, monkeypatch, fill, count, color):
    monkeypatch.chdir(tmp_path)
    row = fill * 99 + "\n"
    failure = "AssertionError: INTERNAL_LABEL\n"
    if color:
        failure = "\x1b[1;31m" + failure.rstrip() + "\x1b[0m\n"
    (tmp_path / "log.py").write_text(
        "open('counter','a').write('x')\n"
        f"print({row!r} * {count} + {failure!r} + {row!r} * {count + 40}, end='')\n"
        "raise SystemExit(1)\n"
    )
    project = cli.Project([], [])
    reply = project.execute("project_run", {"command": "python3 -IB log.py"})
    pointer = re.search(r"via project_output (\{[^}]+\})", reply)
    assert pointer and "Diagnostic pages at " in reply
    page = json.loads(pointer[1])
    assert page["offset"] == (100 * count // 4000) * 4000
    saved = project.execute("project_output", page)
    assert "AssertionError: INTERNAL_LABEL" in saved and "\x1b" not in saved
    assert (tmp_path / "counter").read_text() == "x"
    assert project.state["last_run"]["exit"] == 1


@pytest.mark.parametrize("control", ["\x1b]0;title\x07", "\x1b[2J", "\x1b[31", "\0", "\x1b[9999999999999999999999999999999999999999999999999999999999999999999999m"])
def test_worker_rejects_unsafe_controls(tmp_path, monkeypatch, control):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "log.py").write_text("print('x'*8000+" + repr(control) + "+'x'*12000)\n")
    p = cli.Project([], [])
    assert "via project_output" not in p.execute("project_run", {"command": "python3 -IB log.py"})


def test_sensitive_marker_split_by_color():
    data = "x" * 8000 + "\n-----BEGIN PR\x1b[0mIVATE KEY-----\n" + "x" * 8000
    receipt = {"page_capture": data, "output": "partial"}
    assert not cli._OutputPages().keep(receipt)
    assert "partial" not in receipt["output"]


def test_after_edit_without_preexisting_baseline():
    project = dict(head="new", made=["new"])
    cmd = "python -m pytest -q"
    receipt = dict(head="new", command=cmd, directory="", complete=True, ok=True, exit=0)
    project["last_run"] = receipt
    rules.observe(project, {"command": cmd}, receipt, "....\n4 passed in 0.41s\n", long_repository=True)
    before = json.dumps(project)
    assert rules.current_test(project, "new")
    mem = {}
    assert "public entry point" in rules.behavior_probe(project, mem)
    assert not rules.behavior_probe(project, mem)
    assert json.dumps(project) == before
    for key in ["partial", "delivered_at_limit", "steer_seen", "asset_recovery"]:
        assert not rules.behavior_probe(project, {key: True})
    for key in ["clipped", "capture_incomplete", "checked_tail", "changed_during_run", "truncated"]:
        assert not rules.behavior_probe(dict(project, last_run=dict(receipt, **{key: True})), {})
    row = next(iter(project["check_evidence"].values()))
    for updates in [{"baseline": "old"}, {"status": "failed"}, {"head": "old"}, {"confirmed_summary": False}]:
        assert not rules.behavior_probe(dict(project, check_evidence={"x": dict(row, **updates)}), {})


def test_prior_check_is_still_outstanding_during_behavior_probe():
    project = dict(head="old", made=["old"])
    for head, cmd in [("old", "pytest -q"), ("new", "pytest -q tests/test_api.py")]:
        project.update(head=head, made=[head])
        receipt = dict(head=head, command=cmd, directory="", complete=True, ok=True, exit=0)
        project["last_run"] = receipt
        rules.observe(project, {"command": cmd}, receipt, "....\n4 passed in 0.41s\n", long_repository=True)
    before = json.dumps(project)
    assert rules.behavior_probe(project, {})
    assert not rules.current_test(project, "new")
    assert len(rules.pending(project, "new")) == 1
    assert json.dumps(project) == before
    rules.pending(project, "new")[0]["status"] = "failed"
    assert not rules.behavior_probe(project, {})
