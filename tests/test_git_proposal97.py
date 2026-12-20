"""Git proposal diagnostics preserve the single-action boundary."""
import json
import os
from pathlib import Path
import subprocess

import pytest

from birds import standalone as cli
from birds.canvas import work


@pytest.mark.parametrize("path,title,ok", [
    ("src/a-b.py", "Fix a", True), ("a/-b", "Fix (2)", True),
    ("test/a.test.py", "A"*100, True), ("a", "One: two", True),
    ("src//a", "Fix a", False), ("a/../b", "Fix a", False),
    ("src/a", "Fix\n", False), ("src/a\n", "Title", False),
    ("a", "Fix; echo INJECT", False), ("a", "X"*101, False),
    ("x"*161, "Title", False), ("src/.secret", "x", False),
    ("/tmp/a", "Title", False), ("-flag", "Title", False),
    ("a", "🪿", False), ("x", " Title", False)
])
def test_local_schema(path, title, ok):
    call = {"id":"a", "type":"function", "function":{"name":"project_commit",
            "arguments":json.dumps({"paths":[path],"message":title})}}
    data = {"choices":[{"finish_reason":"tool_calls", "message":{"tool_calls":[call]}}]}
    _,_,info = cli.decode_response(data, diagnostics=True, native=True, repo_tools=True, commit_tool=True)
    assert ("validated_calls" in info) == ok
    if not ok:
        assert info["incomplete_tool_batch"] and info["batch_issue"]["kind"] == "commit"
        for lang in ("fr","en"):
            hint = work._native_retry(info["batch_issue"], lang)
            assert "project_commit" in hint and "INJECT" not in hint
    assert "validated_calls" not in cli.decode_response(data, native=True, repo_tools=True)[2]


@pytest.mark.parametrize("cmd,extra,enabled", [
    ("git add -- a && git commit -m ok", {}, True),
    ("git commit -m 'fix'", {}, True),
    ("git add -- a", {}, False),
    ("git status", {}, False),
    ("pytest", {}, False),
    ("git commit -m ok", {"timed_out":True}, False),
    ("git commit -m ok", {"capture_incomplete":True}, False),
    ("git commit -m ok", {"exit":0}, False),
    ("git commit -m ok", {"output":"other error"}, False),
])
def test_diagnostic(cmd,extra,enabled):
    outcome = {"exit":128, "output":"Author identity unknown\nSECRET", "timed_out":False, **extra}
    note = cli._identity_help({"command":cmd}, outcome)
    assert bool(note) == enabled and "SECRET" not in note
    assert not cli._identity_help({"command":cmd,"directory":"packages"}, outcome)


def test_failed_chain_is_not_replayed(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("LC_ALL", "C")
    def git(*args):
        return subprocess.check_output(["git",*args],timeout=10).decode().strip()
    git("init","-q","-b","main")
    Path("a.py").write_text("n=1\n")
    git("add","a.py")
    git("-c","user.name=Local","-c","user.email=test@example.invalid","commit","-qm","base")
    base=git("rev-parse","HEAD")
    actions=iter(["git switch -c revision", "echo n=2 > a.py",
                  "git add -- a.py && git commit -m 'Edit a'",
                  "git status --short", "git commit -m 'Edit a' -- a.py", "git status --short"])
    visits=[]
    def send(data, timeout):
        command=next(actions,None)
        if command=="git status --short" and not visits:
            assert git("rev-parse","HEAD")==base
            assert git("diff","--cached","--name-only")=="a.py"
            assert any("Earlier commands may have run" in (x.get("content") or "")
                       for x in data["messages"] if x.get("role")=="tool")
            visits.append(True)
        if not command:
            return dict(choices=[dict(message=dict(content="Review."),finish_reason="stop")])
        call=dict(type="function",id="cmd",function=dict(name="project_run",arguments={"command":command}))
        return dict(choices=[dict(message=dict(tool_calls=[call]),finish_reason="tool_calls")])
    cli.session("Fix a.py on a new branch from main and commit your changes.", model="fixture",
                effort="high", transport=send, external_limits=True, prefix=["env"])
    assert visits and git("rev-list","--count",base+"..HEAD")=="1"
    assert git("rev-parse","main")==base and not git("status","--short")
    assert "user.email" not in git("config","--local","--list")
