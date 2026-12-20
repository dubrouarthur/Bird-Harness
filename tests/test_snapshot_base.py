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
STATE = dict(oid=OID, status="clean", branch="master", ref=digest("master"), branches={digest("master"): OID})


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
