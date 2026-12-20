"""Test worktree-relative paths, bounded edit recovery and evidence on isolated clones."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

import pytest

from birds import standalone as cli
from birds.canvas import work, work_evidence
from birds.harness.guard import ToolError


def digest(root):
    return hashlib.sha256(root.encode()).hexdigest()


def decoded(path, *, partner=None, root="/sandbox/checkout", commit=True):
    calls = [dict(id=str(n), type="function", function=dict(name="project_edit",
             arguments=dict(path=p, edits=[dict(old=f"x{n}", new=f"y{n}")])))
             for n, p in enumerate([path, partner if partner is not None else path])]
    data = {"choices": [dict(finish_reason="tool_calls", message=dict(tool_calls=calls))]}
    return cli.decode_response(data, native=True, diagnostics=True, repo_tools=True, commit_tool=commit,
                               worker_root_digest=digest(root) if root else None)[2]


@pytest.mark.parametrize("path", [
    "/sandbox/checkout2/x", "/sandbox/checkout/../y", "/sandbox/checkout//x",
    "/sandbox//checkout/x", "/sandbox/checkout/.git/a", "/sandbox/checkout/./x", "/x",
    "/sandbox/checkout/.x", "/sandbox/checkout/a/b/", "/sandbox/checkout/"+"x"*161,
    "/Sandbox/checkout/x", "/sandbox/checkout/a/../x", "/sandbox/checkout/x\n",
])
def test_invalid_pair(path):
    assert "validated_calls" not in decoded(path)


def test_scoped_pair():
    path = "/sandbox/checkout/src/item.py"
    assert "validated_calls" not in decoded(path, root=None)
    assert "validated_calls" not in decoded(path, commit=False)
    assert "validated_calls" not in decoded(path, partner="/sandbox/checkout/src/other.py")
    merged, = decoded(path)["validated_calls"].calls
    assert merged == dict(name="project_edit", arguments=dict(path="src/item.py",
                         edits=[dict(old="x0", new="y0"), dict(old="x1", new="y1")]))


def test_rejected_match_invalidates_previous_tests(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    src = Path("example.py")
    src.write_text("before\n")
    project = cli.Project([], [])
    before = project.state["head"]
    src.write_text("externally changed PRIVATE\n")
    with pytest.raises(ToolError, match="No edits applied") as exc:
        project.execute("project_edit", dict(path="example.py", edits=[dict(old="before", new="after")]))
    assert "PRIVATE" not in str(exc.value)
    assert src.read_text() == "externally changed PRIVATE\n"
    assert not project.state["made"]
    assert project.state["head"] == project.rpc("head", {})["head"] != before


def test_retry_discriminates_revision_and_file():
    def sig(path, rev):
        return work._tool_error_signature("project_edit", "No edits applied. Inspect lines 2-4.",
                                          {"path": path}, rev)
    assert len({sig("a.py", "1"), sig("b.py","1"), sig("a.py","2")}) == 3
    assert sig("a.py","1") == sig("a.py","1")
    assert "a.py" not in sig("a.py","1")
    assert "project_read" in work.EDIT_RETRY


def test_manual_examples_do_not_override_failed_assertion():
    p = dict(head="r", made=["r"], check_evidence={"k": dict(status="failed", head="r")},
             last_run=dict(command="go run .", head="r", complete=True, ok=True, exit=0))
    mem = {}
    assert not any(work_evidence.first_check_hint(p, mem, n, "project_run") for n in range(1,8))


def test_external_session_relative_commit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))
    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()
    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("x0 = 1\nx1 = 2\n")
    git("add", "calc.py")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    file = str(tmp_path / "calc.py")
    turns = [
        [("project_run", dict(command="git switch -c revision"))],
        [("project_edit", dict(path=file, edits=[dict(old=f"x{i}", new=f"y{i}")])) for i in range(2)],
        [("project_run", dict(command="git diff --stat"))],
        [("project_commit", dict(paths=[file], message="Rename values"))],
    ]
    seen = []
    def send(payload, timeout):
        seen.append(payload)
        assert len(seen) < 14
        assert digest(str(tmp_path)) not in json.dumps(payload)
        if not turns:
            return dict(choices=[dict(message=dict(content="Review."), finish_reason="stop")])
        calls = [dict(id=f"x{len(seen)}_{i}", type="function", function=dict(name=k, arguments=a))
                 for i, (k, a) in enumerate(turns.pop(0))]
        return dict(choices=[dict(message=dict(tool_calls=calls), finish_reason="tool_calls")])

    cli.session("Fix calc on a new branch from main and commit your changes.",
                model="fixture", effort="high", prefix=["env"], transport=send, external_limits=True)
    assert not turns
    assert git("rev-parse", "main") == base
    assert git("rev-list", "--count", base+"..HEAD") == "1"
    assert git("show", "HEAD:calc.py") == "y0 = 1\ny1 = 2"
    assert git("status", "--porcelain") == ""
