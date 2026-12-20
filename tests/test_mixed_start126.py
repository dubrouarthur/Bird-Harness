"""Fresh read after distinct opening format errors. No rejected path or action may survive."""
import hashlib
from itertools import permutations
import json

import pytest

from birds import standalone as cli
from birds.canvas import work

MARK = "discarded_canary"
TASK = "Fix calc on a new branch from main and commit your changes."
ORDERS = sorted({"".join(p) for p in permutations("GGMMS")})


def replay(monkeypatch, sequence, *, disable=False, mode="normal"):
    ref = hashlib.sha256(b"main").hexdigest()
    first = []
    actual = []
    restricted = []
    issued = []
    def rpc(self, kind, args):
        assert MARK not in str(args)
        if kind == "head":
            return {"head": "base"}
        if kind == "git_receipt":
            return dict(head="base", status="clean", oid="a"*40, changed=False,
                        ref=ref, branch="main", branches={ref:"a"*40})
        if kind == "project_write":
            actual.append("write")
            return dict(head="written", output="saved")
        if kind == "project_read":
            actual.append(args["path"])
            return dict(head="base", output="Total lines: 1\n1: value\n")
        assert kind == "project_run"
        actual.append(args["command"])
        return dict(head="base", output="ok", exit=0, timed_out=False)

    def call(name, **args):
        return {"type":"function", "function":{"name":name, "arguments":json.dumps(args)}}

    def send(payload, timeout):
        assert MARK not in json.dumps(payload)
        tools = {t["function"]["name"]: t["function"]["parameters"] for t in payload.get("tools", [])}
        if not first:
            first.extend(tools)
        n = len(issued)
        assert n < len(sequence) + 5
        single = set(tools)=={"project_read"} and set(tools["project_read"]["properties"])=={"path"}
        issued.append(single)
        token = sequence[n] if n < len(sequence) else ""
        if single:
            restricted.append(n)
            assert not payload.get("parallel_tool_calls")
            fresh = call("project_read", path="fresh")
            ops = {"shell": [call("project_run", command="echo "+MARK)],
                   "pair": [fresh, fresh], "edit": [call("project_write", path=MARK, content="no")],
                   "again": [call("project_run", command="echo "+MARK), call("project_run", command="pwd")],
                   "range": [call("project_read", path=MARK, start=1)]}.get(mode, [fresh])
        elif token=="G":
            ops = [call("project_run", command="git status --short" if "git status --short" not in actual else "git switch -c demo")]
        elif token=="M":
            ops = [call("project_run", command="echo "+MARK), call("project_run", command="pwd")]
        elif token=="S":
            ops = [call("project_run", unexpected=MARK)]
        elif token=="W":
            ops = [call("project_write", path="calc", content="a")]
        elif n and issued[-2] and mode=="normal":
            assert "project_run" in tools
            ops = [call("project_read", path="restored")]
        else:
            return {"choices":[{"message":{"content":"Review incomplete."},"finish_reason":"stop"}]}
        return {"choices":[{"message":{"tool_calls":ops},"finish_reason":"tool_calls"}]}

    old = work.Loop.run
    def wrap(self,*a,**kw):
        if disable:
            self.live.pop("opening_read", None)
        if mode in ("tainted", "ask_runs"):
            setattr(self.policy, mode, True)
        if mode == "page":
            self.extra["page"] = True
        return old(self,*a,**kw)

    with monkeypatch.context() as mp:
        mp.setattr(cli.Project, "rpc", rpc)
        mp.setattr(work.Loop, "run", wrap)
        out = cli.session(TASK, model="fixture", effort="high", prefix=["runner"] if mode!="library" else [],
                          transport=send, external_limits=mode!="local")
    assert MARK not in json.dumps(out)
    assert out["outstanding"]
    return out, actual, restricted, len(issued)


@pytest.mark.parametrize("order", ORDERS)
def test_opening_orders(monkeypatch, order):
    def stats(r):
        out, calls, gates, n = r
        return out["stop"], calls, gates, n
    baseline = replay(monkeypatch, order, disable=True)
    candidate = replay(monkeypatch, order)
    old, executed, _, _ = baseline
    new, actual, restricted, n = candidate
    if old["work_counters"].get("stop_invalid_batch") and len(executed)==2 and baseline[3]==5:
        assert actual == executed + ["fresh", "restored"]
        assert restricted == [5]
        assert new["stop"] == "answer" and n == 9  # includes the unsatisfied delivery review
        assert new["work_counters"]["opening_read"] == 1
        assert new["work_counters"]["malformed_calls"] == 3
    elif not restricted:
        assert stats(candidate)==stats(baseline)
    else:
        assert old["stop"] == "empty_output" and executed and actual[:len(executed)]==executed
        assert actual[len(executed)] == "fresh"


@pytest.mark.parametrize("mode", ["shell","edit","pair","again","range"])
def test_empty_is_safer_than_a_replayed_operation(monkeypatch,mode):
    result, calls, restricted, n = replay(monkeypatch,"GGMMS",mode=mode)
    assert calls == ["git status --short","git switch -c demo"]
    assert restricted == [5] and n==6 and result["stop"]=="empty_output"


@pytest.mark.parametrize("mode", ["library","local","tainted","ask_runs","page"])
def test_no_ambient_repair_privilege(monkeypatch,mode):
    data = replay(monkeypatch,"GGMMS",mode=mode)
    assert data[2]==[] and data[0]["stop"]=="empty_output"


@pytest.mark.parametrize("sequence", ["MMS","GSS","GMMM","GWMMS","GGMGS"])
def test_guarded_histories(monkeypatch, sequence):
    data = replay(monkeypatch,sequence)
    assert not data[2]


@pytest.mark.parametrize("order", ["GGMMS", "GGSMM", "GMGMS", "MGGMS"])
@pytest.mark.parametrize("enabled", [False, True])
def test_local_delivery_after_invalid_groups(monkeypatch, tmp_path, order, enabled):
    """Real Git, real unittest, isolated CLI. Only model responses are scripted."""
    import os
    from pathlib import Path
    import subprocess

    root = tmp_path / "demo"
    root.mkdir()
    monkeypatch.chdir(root)
    for name in list(os.environ):
        if name.startswith(("GIT_", "HF_TOKEN")) or name == "EMAIL":
            monkeypatch.delenv(name)
    monkeypatch.setenv("BIRD_API_KEY", "meter-fixture")
    monkeypatch.setenv("HOME", str(tmp_path))
    def git(*args):
        return subprocess.check_output(["git", *args], text=True, timeout=10).strip()
    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("value = 1\n")
    Path("test_calc.py").write_text("import unittest, calc\nclass Test(unittest.TestCase):\n"
                                    "    def test_value(self): self.assertEqual(calc.value, 2)\n")
    git("add", "--", "calc.py", "test_calc.py")
    git("-c", "user.name=Seed", "-c", "user.email=seed@example.invalid", "commit", "-qm", "Initial")
    baseline = git("rev-parse", "HEAD")
    transitions, delivered = [], []
    route = iter(["git status --short", "git switch -c demo"])
    old = work.Loop.run
    def controller(self, *args, **kwargs):
        if not enabled:
            self.live.pop("opening_read", None)
        return old(self, *args, **kwargs)

    def call(tool, **args):
        return {"type":"function", "function":{"name":tool, "arguments":json.dumps(args)}}
    finish = [
        call("project_read", path="calc.py"),
        call("project_edit", path="calc.py", edits=[{"old":"value = 1", "new":"value = 2"}]),
        call("project_run", command="python3 -m unittest -q test_calc.py"),
        call("project_commit", paths=["calc.py"], message="Update calculation"),
    ]
    def send(client, url, payload, timeout):
        assert MARK not in json.dumps(payload)
        n = len(transitions)
        transitions.append(n)
        assert n < 12
        if n < len(order):
            kind = order[n]
            if kind == "G":
                ops = [call("project_run", command=next(route))]
            elif kind == "S":
                ops = [call("project_run", unexpected=MARK)]
            else:
                ops = [call("project_run", command="echo "+MARK), call("project_run", command="pwd")]
        elif finish:
            if n==5:
                assert [t["function"]["name"] for t in payload["tools"]]==["project_read"]
            ops = [finish.pop(0)]
        else:
            return {"choices":[{"message":{"content":"Done."},"finish_reason":"stop"}]}
        return {"choices":[{"message":{"tool_calls":ops},"finish_reason":"tool_calls"}]}

    execute = cli.Project.execute
    def dispatch(self, name, args):
        assert MARK not in str(args)
        delivered.append(name)
        return execute(self, name, args)
    monkeypatch.setattr(cli.Project, "execute", dispatch)
    monkeypatch.setattr(work.Loop, "run", controller)
    monkeypatch.setattr(cli, "_post_completion", send)
    task, trace = tmp_path / "task", tmp_path / "trace.json"
    task.write_text("Fix calc on a new branch from main, run unittest and commit your changes.")
    result = cli.main(["--isolated", "--external-limits", "--task-file", str(task),
                       "--trajectory", str(trace), "--base-url", "https://meter.invalid/v1"])
    assert MARK not in trace.read_text()
    assert git("rev-parse", "main")==baseline and not git("status", "--porcelain")
    assert git("branch", "--show-current")=="demo"
    assert delivered[:2]==["project_run", "project_run"]
    if enabled:
        assert len(transitions)==10 and result==0
        assert delivered[2:]==["project_read","project_edit","project_run","project_commit"]
        assert git("rev-parse", "HEAD^")==baseline and git("show","HEAD:calc.py")=="value = 2"
        assert git("diff", "--name-only", baseline)=="calc.py"
    else:
        assert len(transitions)==5 and result==1
        assert len(delivered)==2 and git("rev-parse", "HEAD")==baseline
