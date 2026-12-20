"""Authenticated local root, never permission to rerun an absolute command."""
import json
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

from birds import standalone
from birds.canvas import work_evidence as rules

ROOT_CHECK = "cd /private/workspace && pytest -q"


def observe(project, command=ROOT_CHECK, *, head="h", code=0, directory="",
            report="1 passed in 0.02s", **extra):
    args = {"command":command, "directory":directory}
    receipt = {**args, "head":head, "complete":True, "ok":code == 0, "exit":code, **extra}
    project.update(head=head, last_run=receipt)
    rules.observe(project,args,receipt,report)
    return receipt


def test_a_failure_under_confirmed_root_survives_status_and_other_passes():
    project = {"made":["h"]}
    observe(project,"pytest test_a.py")
    assert rules.current_test(project,"h")
    rc = observe(project,code=1,report="1 failed in 0.02s",root_cd=True)
    assert not rules.replayable(rc)
    observe(project,"git status --short",report="")
    assert not rules.current_test(project,"h")
    assert rules.current_failure(project,"h",{"command":"git add -- file.py"})
    observe(project,"pytest -q")
    assert [r["status"] for r in rules.pending(project,"h")] == ["failed"]
    assert "private" not in json.dumps(project["check_evidence"])
    observe(project,root_cd=True)
    assert rules.current_test(project,"h")
    assert len(project["check_evidence"]) == 3


def test_even_a_passing_observation_does_not_authorize_replay():
    project = {}
    receipt = observe(project,root_cd=True)
    assert rules.current_test(project,"h") and not rules.replayable(receipt)
    assert rules.retry(project,"h2",subdirectories=True) is None
    row, = project["check_evidence"].values()
    assert "command" not in row and "directory" not in row
    assert "private" not in json.dumps(row)
    observe(project)
    observe(project,"git status",report="")
    assert not rules.current_test(project,"h")
    assert rules.pending(project,"h")[0]["status"] == "unknown"


@pytest.mark.parametrize("cmd", [
    "cd /tmp/../applet && pytest", "cd //applet && pytest", "cd /p/. && pytest",
    "cd / && pytest", "cd $HERE && pytest", "cd /pkg; pytest", "cd /pkg && pytest | tail",
    "cd /pkg && pytest || true", "cd /pkg && pytest\necho", "cd /pkg && pytest 2>&1",
    "cd /pkg && pytest --collect-only", "cd /pkg && env Q=1 pytest", "cd /pkg && echo pytest",
    "cd /pkg && (pytest)", "cd /pkg && pytest $(id)", "cd /pkg && pytest >out",
    "cd /pkg && pytest -q --version", "cd /pkg && pytest '$ARG'",
])
def test_even_a_spurious_marker_cannot_cover_an_ambiguous_suite(cmd):
    project = {}
    observe(project,cmd,root_cd=True)
    assert not project.get("check_evidence") and not rules.current_test(project,"h")
    assert not rules.retry(project,"h2",subdirectories=True)


@pytest.mark.parametrize("extra", [
    {"root_cd":1}, {"root_cd":"true"}, {"root_cd":False}, {"root_cd":None},
    {"directory":"sub"}, {"background":True}, {"complete":False}, {"unverified":True},
    {"changed_during_run":True}, {"timed_out":True}, {"empty_suite":True},
    {"report":"1 failed in 0.20s"}, {"report":"0 passed in 1.0s"},
])
def test_no_weak_receipt_can_supply_a_pass(extra):
    project = {}
    observe(project,**{"root_cd":True,**extra})
    assert not rules.current_test(project,"h") and not rules.retry(project,"h2",subdirectories=True)


@pytest.fixture
def local(tmp_path,monkeypatch):
    if not shutil.which("env") or not Path("/bin/sh").is_file():
        pytest.skip("This worker needs a POSIX shell")
    root=tmp_path / "demo"
    root.mkdir()
    monkeypatch.chdir(root)
    root = Path.cwd()
    if not re.fullmatch(r"/[A-Za-z0-9_./-]{1,255}",str(root)):
        pytest.skip("Need an unquoted absolute project path")
    prefix=["env","-i",f"HOME={tmp_path}",f"TMPDIR={tmp_path}", "LANG=C.UTF-8",
            f"PATH={Path(sys.executable).parent}{os.pathsep}/usr/bin:/bin",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1","GIT_CONFIG_NOSYSTEM=1"]
    return root,prefix


def test_real_worker_uses_its_own_root_and_ignores_flags_and_aliases(local):
    root, prefix = local
    (root/"sub").mkdir()
    (root/"alias").symlink_to(root,target_is_directory=True)
    p = standalone.Project(prefix,[])
    for directory,path,confirmed in [
        ("",root,True), ("",root/"sub",False), ("",root/"alias",False), ("sub",root,False)
    ]:
        r = p.rpc("project_run",{"command":f"cd {path} && true","directory":directory,"root_cd":True})
        assert r["exit"] == 0
        assert r.get("root_cd",False) is confirmed
        assert str(root) not in json.dumps(r)
    r = p.rpc("project_run",{"command":f"cd {root} && true | tail"})
    assert not r.get("root_cd")


@pytest.mark.parametrize("passing",[True,False])
def test_explicit_worker_test_end_to_end(local,passing):
    root,prefix=local
    (root/"test_demo.py").write_text(f"def test_total(): assert 1 + 2 == {3 if passing else 4}\n")
    cmd=f"cd {root} && python3 -m pytest -q -p no:cacheprovider test_demo.py"
    sends=[]
    def send(payload,timeout):
        sends.append(1)
        assert len(sends) <= 5
        if len(sends) == 1:
            call={"id":"run","type":"function","function":{"name":"project_run","arguments":{"command":cmd}}}
            return {"choices":[{"message":{"tool_calls":[call]},"finish_reason":"tool_calls"}]}
        return {"choices":[{"message":{"content":"Done."},"finish_reason":"stop"}]}
    conversation={"worker":tuple(prefix), "model":"fixture"}
    res=standalone.session("Run pytest.",model="fixture",transport=send,prefix=prefix,
                           effort="default",external_limits=False,conversation=conversation)
    assert res["stop"]=="answer"
    if passing:
        assert not res["outstanding"]
    else:
        assert "failed" in res["outstanding"]
    ledger=conversation["check_evidence"]
    row,=ledger.values()
    assert "command" not in row and str(root) not in json.dumps(ledger)
    assert row["status"]==("ok" if passing else "failed")
