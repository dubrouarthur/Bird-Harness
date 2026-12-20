"""Host-only default resolution for isolated, pinned, single-branch snapshots."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest
from birds import standalone as cli


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


OID = "1" * 40
STATE = dict(offline=True, oid=OID, status="clean", branch="master", ref=digest("master"), branches={digest("master"): OID})


@pytest.mark.parametrize("patch", [
    {"status": "dirty"}, {"status": "unknown"}, {"oid": "2"*40}, {"branch": "other"},
    {"branch": ""}, {"branches": {}}, {"ref": digest("other")},
    {"branches": {digest("master"): OID, digest("main"): OID}},
    {"branches": {digest("master"): OID, digest("feature"): OID}},
    {"branches": {digest("master"): "2"*40}},
])
def test_reject_ambiguous_snapshot(patch):
    assert not cli._snapshot_base({**STATE, **patch}, digest("main"), OID)


def test_literal_pair_only():
    assert cli._snapshot_base(STATE, digest("main"), OID) == STATE["ref"]
    for s in ["Master", "release/main", "main.bak", "origin/main", "master", "feature", "HEAD"]:
        assert not cli._snapshot_base(STATE, digest(s), OID)
    for pin in (None, OID[:-1], "2"*40):
        assert not cli._snapshot_base(STATE, digest("main"), pin)


@pytest.mark.parametrize("bad", [
    {"external_limits": False}, {"prefix": []}, {"read_only": True}, {"conversation": {}},
    {"git_contract": {}}, {"snapshot_default_oid": "1"*7}, {"snapshot_default_oid": True},
])
def test_cannot_invoke_from_ordinary_session(bad):
    opts = dict(model="fixture", effort="high", prefix=["env"], transport=None,
                external_limits=True, snapshot_default_oid=OID)
    with pytest.raises(ValueError, match="isolated external worker"):
        cli.session("Make a commit.", **{**opts, **bad})


@pytest.mark.parametrize("case", ["permitted", "strict", "wrong", "moved", "appeared", "no_switch", "normal"])
def test_worker_checks_actual_ref_and_discloses_fallback(tmp_path, monkeypatch, case):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))
    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    start = "main" if case == "normal" else "master"
    git("init", "-q", "-b", start)
    Path("price.py").write_text("value=1\n")
    git("add", "price.py")
    git("-c", "user.name=Local", "-c", "user.email=local@example.invalid", "commit", "-qm", "Initial")
    oid = git("rev-parse", "HEAD")
    pin = None if case == "strict" else "0"*40 if case == "wrong" else oid
    script = iter(([] if case == "no_switch" else ["git switch -c revision"]) +
                  ["sed -i s/value=1/value=2/ price.py", "git diff --stat", "git add -- price.py",
                   "git commit -m repair -- price.py", "git status --short"])
    seen = []

    def send(payload, timeout):
        seen.append(json.dumps(payload["messages"]))
        cmd = next(script, None)
        if not cmd:
            return dict(choices=[dict(message=dict(content="Review complete."), finish_reason="stop")])
        if cmd == "git diff --stat":
            if case == "appeared":
                git("branch", "main")
            if case == "moved":
                git("branch", "-m", "master", "previous")
        call = dict(type="function", id=f"op{len(seen)}", function=dict(name="project_run", arguments=dict(command=cmd)))
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])

    result = cli.session("Fix the value on a new branch from main and commit your changes.",
                         model="fixture", effort="high", transport=send, external_limits=True,
                         prefix=["env"], snapshot_default_oid=pin)
    assert ("pinned revision" in seen[0]) == result["snapshot_fallback"]
    assert bool(result["snapshot_fallback"]) == (case not in ("strict", "wrong", "normal"))
    assert (git("rev-parse", "HEAD") != oid) == (case in ("permitted", "normal"))
    assert git("rev-parse", "previous" if case=="moved" else start) == oid
    if case == "permitted":
        assert "unverified" in result["outstanding"] and "host-pinned" in result["answer"]
        assert git("status", "--porcelain") == ""
        assert git("branch", "--list", "main") == ""
        assert git("branch", "--show-current") == "revision"
        assert git("show", "HEAD:price.py") == "value=2"
    assert all(isinstance(v, int) or k == "halt" for k,v in result["work_counters"].items())


@pytest.mark.parametrize("case", [
    "valid", "wrong", "no_ref", "remote", "late_remote", "changed", "appeared", "wrong_target",
    "dirty", "two_branches", "switched", "other_path", "no_approval", "detached",
])
def test_offline_snapshot_dedicated_delivery(tmp_path, monkeypatch, case):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))
    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "trunk")
    Path("value.py").write_text("value = 1\n")
    git("add", "value.py")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    if case == "remote":
        git("remote", "add", "origin", "file:///nonexistent")
    if case == "two_branches":
        git("branch", "old")
    if case == "dirty":
        Path("other").write_text("unrelated\n")
    if case == "detached":
        git("switch", "--detach", "-q", base)

    task = "Implement the change on a new branch from main and commit everything when you are done."
    if case == "wrong_target":
        task = task.replace("from main", "from stable")
    if case == "no_approval":
        task = "Implement the change on a new branch from main. Do not commit."
    expected = case in ("valid", "late_remote", "changed", "appeared", "switched", "other_path")
    actions = [
        ("project_run", dict(command="git switch -c revision")),
        ("project_write", dict(path="value.py", content="value = 2\n")),
        ("project_write", dict(path="test_value.py", content="from value import value\nassert value == 2\n")),
        ("project_run", dict(command="python3 test_value.py")),
        ("project_run", dict(command="git diff --stat")),
        ("project_commit", {"paths": ["value.py", "test_value.py"], "message": "Update and test value"}),
    ] if expected else []
    seen = []

    def send(payload, timeout):
        seen.append(any(t["function"]["name"] == "project_commit" for t in payload.get("tools", [])))
        assert len(seen) <= 16
        if not actions:
            return dict(choices=[dict(message=dict(content="Review."), finish_reason="stop")])
        name, args = actions.pop(0)
        if name == "project_commit":
            if case == "late_remote":
                git("remote", "add", "origin", "file:///nonexistent")
            if case == "appeared":
                git("branch", "main")
            if case == "changed":
                git("branch", "-m", "trunk", "previous")
            if case == "switched":
                git("switch", "-q", "trunk")
            if case == "other_path":
                Path("other").write_text("unrelated\n")
        call = dict(type="function", id=f"op{len(seen)}", function=dict(name=name, arguments=args))
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])

    result = cli.session(task, model="fixture", effort="high", prefix=["env"], transport=send, external_limits=True,
                         snapshot_default_oid=base,
                         snapshot_default_ref={"wrong": "old", "no_ref": None}.get(case, "trunk"))
    assert not actions
    assert result["snapshot_fallback"] == seen[0] == expected
    assert (git("rev-parse", "HEAD") != base) == (case == "valid")
    assert git("rev-parse", "previous" if case == "changed" else "trunk") == base
    assert bool(git("branch", "--list", "main")) == (case == "appeared")
    if expected:
        assert "host-pinned" in result["answer"] and "unverified" in result["outstanding"]
    if case == "valid":
        assert git("status", "--porcelain") == ""
        assert git("branch", "--show-current") == "revision"
        assert sorted(git("diff", "--name-only", base, "HEAD").splitlines()) == ["test_value.py", "value.py"]


@pytest.mark.parametrize("ref", [True, "..", "a..b", "branch/feature", "abc\n", "-bad", "", "a"*102])
def test_invalid_snapshot_reference(ref):
    with pytest.raises(ValueError, match="pinned offline default"):
        cli.session("Commit changes.", model="fixture", effort="high", prefix=["env"], transport=None,
                    external_limits=True, snapshot_default_oid=OID, snapshot_default_ref=ref)
