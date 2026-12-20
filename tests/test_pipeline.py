"""Only source-window coverage changes. No command or permission is inferred."""
from pathlib import Path

import pytest

from birds import standalone
from birds.canvas import work_evidence as ev


def measure(mem, cmd, body, *, directory="", receipt=None, **extras):
    args = {"command": cmd, "directory": directory, **extras}
    last = dict(command=cmd.strip(), directory=directory, head="before", exit=0, complete=True, ok=True)
    last.update(receipt or {})
    project = {"head": "before", "last_run": last}
    return ev.source_window(project, mem, "before", args, "exit 0\n"+body)


@pytest.mark.parametrize("command,body", [
    ("cat x.py | sed -n '4,6p'", "abc\n  nested\nxyz\n"),
    ('cat -- "x.py"|sed -n "4,6p"', "abc\n  nested\nxyz"),
    ("nl -ba x.py | sed -n 4,6p", "     4\tabc\n     5\t  nested\n     6\txyz\n"),
    ("nl  -ba -- './x.py' | sed -n '4,6p'", "     4\tabc\n     5\t  nested\n     6\txyz"),
])
def test_complete_window_shares_line_identity(command, body):
    state={}
    assert ev.literal_source(command, "") is None
    assert measure(state, command, body, directory="src")== (3,3)
    assert measure(state, "sed -n '4,6p' src/x.py","abc\n  nested\nxyz\n")== (3,0)
    assert measure(state, "cat src/x.py | sed -n 5p","  nested")== (1,0)
    assert measure(state, "cat src/x.py | sed -n 5p","  different")== (1,1)
    assert measure(state, "cat src/y.py | sed -n 5p","  nested")== (1,1)
    assert measure(state, "cat src/x.py | sed -n 7p","  nested")== (1,1)
    assert all(token not in repr(state) for token in ("nested","different","src/","x.py"))


@pytest.mark.parametrize("cmd", [
    "cat f.py | tail", "cat f.py || sed -n 1p", "cat f.py |& sed -n 1p",
    "cat f.py | sed -n 1p; true", "cat f.py | sed -n 1p | head",
    "cat f.py > out | sed -n 1p", "cat -n f.py | sed -n 1p",
    "cat f.py b.py | sed -n 1p", "cd src && cat f.py | sed -n 1p",
    "cat ../f.py | sed -n 1p", "cat $F | sed -n 1p", "cat *.py | sed -n 1p",
    "cat f.py | sed -in 1p", "cat f.py | sed -n '/a/p'", "cat f.py | sed -n 0p",
    "cat f.py | sed -n 10,1p", "cat f.py | sed -n 1p\n", "cat f.py | sed -n 1p # note",
    "cat f.py | sed -n '1p;1w out'", "cat f.py | sed -n 1p 2>&1",
    "nl f.py | sed -n 1p", "nl -ba -w9 f.py | sed -n 1p",
    "cat - | sed -n 1p", "cat f.py | sed -n '1p\"", "cat 'f.py | sed -n 1p'",
])
def test_other_commands_do_not_gain_coverage(cmd):
    state={}
    assert measure(state,cmd,"     1\tvalue\n") is None
    assert state=={}


@pytest.mark.parametrize("cmd,text", [
    ("cat f.py | sed -n 1,2p","one\n"),
    ("cat f.py | sed -n 1p","one\ntwo\n"),
    ("cat f.py | sed -n 1p","cat: missing: No such file or directory\n"),
    ("cat f.py | sed -n 1p","/bin/sh: cat: command not found\n"),
    ("cat f.py | sed -n 1p","[... 888 bytes omitted ...]\n"),
    ("cat f.py | sed -n 1p","\x1b[0mvalue\n"),
    ("cat f.py | sed -n 1p","x"*14001),
    ("nl -ba f.py | sed -n 1,2p","     1\tone\n     3\ttwo\n"),
    ("nl -ba f.py | sed -n 1,2p","     1\tone\n     1\ttwo\n"),
    ("nl -ba f.py | sed -n 1,2p","     1\tone\n     2 two\n"),
    ("nl -ba f.py | sed -n 1p","1\tone\n"),
    ("nl -ba f.py | sed -n 1p","     1\t\n"),
])
def test_partial_malformed_or_ambiguous_bodies_are_atomic(cmd,text):
    state={}
    assert measure(state,cmd,text) is None
    assert not state


@pytest.mark.parametrize("overrides",[
    {"ok":False}, {"complete":False}, {"timed_out":True}, {"head":"other"},
    {"exit":1}, {"exit":False}, {"unverified":True}, {"changed_during_run":True},
    {"background":True}, {"directory":"other"}, {"command":"other"}, {"error":"failed"},
])
def test_requires_real_receipt(overrides):
    state={}
    cmd="cat f.py | sed -n 1p"
    assert measure(state,cmd,"data\n",receipt=overrides) is None
    assert measure(state,cmd,"data\n",background=True) is None
    assert not state


def test_real_pipeline_preserves_blanks_and_new_ranges(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("source.py").write_text("one\n\n   three\n   four\nfive\n")
    state={}
    project=standalone.Project([],[])
    for cmd,want in [
        ("nl -ba source.py | sed -n '1,4p'",(3,3)),
        ("cat source.py | sed -n '2,4p'",(2,0)),
        ("sed -n '1,3p' source.py",(2,0)),
        ("nl -ba source.py | sed -n '3,5p'",(3,1)),
    ]:
        head=project.state["head"]
        args={"command":cmd}
        body=project.execute("project_run",args)
        assert ev.source_window(project.state,state,head,args,body)==want


@pytest.mark.parametrize("reader", ["nl -ba","cat"])
def test_real_recovery_after_inspection(monkeypatch,tmp_path,reader):
    """Previously seen rows should not prevent a real repair and verified delivery."""
    import os
    import subprocess

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME",str(tmp_path))
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL","XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    def git(*args):
        return subprocess.check_output(["git",*args],timeout=10).decode().strip()
    git("init","-q","-b","main")
    git("config","--local","user.name","Local Test")
    git("config","--local","user.email","offline@example.invalid")
    Path("source.py").write_text("CAP=10\n"+"".join(f"FLAG_{i}=True\n" for i in range(18)))
    Path("test_cap.py").write_text(
        "import unittest, source\nclass Test(unittest.TestCase):\n"
        "    def test_limit(self): self.assertEqual(source.CAP,12)\n")
    git("add","--","source.py","test_cap.py")
    git("commit","-qm","Setup")
    base=git("rev-parse","HEAD")
    def shell(cmd):
        return "project_run",dict(command=cmd)
    steps=[shell(f"{reader} source.py | sed -n '{i},18p'") for i in range(1,7)]
    steps.append(("project_edit",dict(path="source.py",edits=[dict(old="CAP=10",new="CAP=12")])))
    steps.extend(map(shell,["python3 -m unittest -q test_cap","git status --short","git diff --stat",
                            "git add -- source.py","git commit -m fix -- source.py"]))
    plan=iter(steps)
    def model(payload,timeout):
        action=next(plan,None)
        if action is None:
            return dict(choices=[dict(message=dict(content="Finished."),finish_reason="stop")])
        name,args=action
        tool=dict(type="function",function=dict(name=name,arguments=args))
        return dict(choices=[dict(message=dict(tool_calls=[tool]),finish_reason="tool_calls")])
    result=standalone.session("Fix it and commit your changes.",transport=model,
                              prefix=[],model="offline",effort="high",external_limits=True)
    assert result["stop"]=="answer" and not result["outstanding"]
    assert git("diff","--name-only",base,"HEAD")=="source.py"
    assert not git("status","--porcelain")
    assert git("show","HEAD:source.py").startswith("CAP=12")
