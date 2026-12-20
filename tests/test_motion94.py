"""Regression probes for near-duplicate views, continuity and actual command counts."""
import re
from unittest.mock import patch

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules
from test_pipeline import measure


@pytest.mark.parametrize("native", [True, False])
@pytest.mark.parametrize("reset", ["path", "head", "generation", "jump", "fresh", "small", "uncertain", "none"])
def test_drift_requires_a_single_measured_sequence(native, reset):
    view = rules.ReadMotion()
    for i in range(1, 6):
        final = i == 5
        idx = i + (120 if final and reset == "jump" else 0)
        path = "other.py" if final and reset == "path" else "code.py"
        head = "b" if final and reset == "head" else "a"
        generation = i + int(final and reset == "generation")
        coverage = {"fresh": (120, 35), "small": (12, 1), "uncertain": None}.get(reset, (120, 1))
        if native:
            name, args = "project_read", dict(path=path, start=idx)
        else:
            name, args = "project_run", dict(command=f"sed -n '{idx},{idx+119}p' {path}")
        assert view.observe(generation, head, name, args, coverage) == (final and reset == "none")
        assert path not in repr(vars(view))


def test_eof_positions_are_not_absolute_line_numbers():
    mem = {}
    assert measure(mem, "tail -n 4 file", "a\nb\nc\nd\n") == (4,4)
    assert measure(mem, "tail -n 3 ./file", "b\nc\nd") == (3,0)
    assert measure(mem, "tail -n 4 file", "x\nb\nc\nd\n") == (4,1)
    assert measure(mem, "tail -n 4 file", "a\nb\nc\nd\n", directory="src") == (4,4)
    assert measure(mem, "sed -n '2,4p' file", "b\nc\nd\n") == (3,3)
    assert "file" not in repr(mem)


@pytest.mark.parametrize("cmd,body", [
    ("tail -n 2 data", "a\nb\nc"), ("tail -n 3 data; true", "a\nb"),
    ("tail -n 2 data", "a\nbytes omitted"), ("tail -n 2 data", "tail: error\na"),
    ("tail -n 2 data", "a\0b\nc"), ("tail -n 2 ../data", "a\nb"),
    ("tail -n 2 *.py", "a\nb"), ("tail -n 2 data | cat", "a\nb"),
])
def test_unmeasured(cmd, body):
    assert measure({}, cmd, body) is None


def run_loop(actions, fail_until=0):
    state = {"calls":0, "shell":0, "edits":0, "notices":[], "ran":[], "warned":False}

    def rpc(self, name, args):
        head = str(state["edits"])
        if name == "head":
            return dict(head=head)
        if name == "git_receipt":
            return dict(head=head, status="clean", oid="a"*40, changed=False, branch="main")
        if name == "project_write":
            state["edits"] += 1
            state["content"] = args["content"]
            return dict(head=str(state["edits"]), output="Saved")
        if name == "project_read":
            return dict(head=head, output="Total lines: 1\n1: "+state.get("content", "value = 0"))
        assert name == "project_run"
        state["shell"] += 1
        cmd = args["command"]
        state["ran"].append(cmd)
        if match := re.fullmatch("sed -n '([0-9]+),[0-9]+p' file.py", cmd):
            start = int(match[1])
            text = "\n".join(f"line {x}" for x in range(start, start+120))
            return dict(head=head, exit=0, timed_out=False, output=text)
        err = state["shell"] <= fail_until
        return dict(head=head, exit=int(err), timed_out=False,
                    output="AssertionError: expected 4" if err else "complete")

    def send(payload, timeout):
        state["calls"] += 1
        assert state["calls"] <= 120
        for row in payload["messages"]:
            t = row.get("content", "")
            if row["role"] == "tool":
                state["notices"].extend(re.findall("already ran ([0-9]+) times", t))
                if "Successive ranges almost entirely overlap" in t:
                    state["warned"] = True
        if actions and payload.get("tools"):
            name, args = actions.pop(0)
            call = dict(type="function", id=f't{state["calls"]}', function=dict(name=name, arguments=args))
            return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])
        return dict(choices=[dict(message=dict(content="Review."), finish_reason="stop")])

    with patch.object(cli.Project, "rpc", rpc):
        result = cli.session("Fix it and commit your changes.", transport=send, model="fixture",
                             effort="high", prefix=[], context_window=1048576,
                             max_output_tokens=393216, external_limits=True)
    return state, result


def read(i):
    return "project_run", dict(command=f"sed -n '{i},{i+119}p' file.py")


check = ("project_run", dict(command="python check.py"))


def edit(i):
    return "project_edit", dict(path="file.py", edits=[dict(old=f"value = {i}", new=f"value = {i+1}")])


def test_drift_vs_new_ranges():
    state, r = run_loop([read(i) for i in range(1,97)])
    assert state["warned"] and 5 <= state["shell"] < 20
    assert r["stop"] == "no_progress" and r["work_counters"]["drifting_views"] > 0
    state, r = run_loop([read(1+120*i) for i in range(96)])
    assert state["shell"] == 96 and not state["warned"]
    assert r["stop"] == "answer"


def test_course_correction_is_allowed():
    state, r = run_loop([read(i) for i in range(1,7)] + [read(500), edit(0), check])
    assert state["warned"] and state["edits"] == 1
    assert state["ran"][-1] == "python check.py" and r["stop"] == "answer"


def test_refusals_do_not_fabricate_receipts():
    state, r = run_loop([check]*6)
    assert state["shell"] == 2 and set(state["notices"]) == {"2"}
    assert r["work_counters"]["runs_refused"] == 4


def test_reproduction_survives_two_actual_corrections():
    state, r = run_loop([check, edit(0), check, edit(1), check, edit(2), check], fail_until=3)
    assert state["shell"] == 4 and state["edits"] == 3
    assert r["work_counters"]["retry_after_edit"] == 3
    assert r["stop"] == "answer"
