"""A retry after a confirmed edit must start with fresh evidence, never a discarded command."""
import json

import pytest

from birds import standalone as cli

MARK = "REJECTED_ARGUMENT_121"


def call(kind, **args):
    return {"function": {"name": kind, "arguments": json.dumps(args)}}


READ = call("project_read", path="result.py")
RUN = call("project_run", command="echo absent")
SAVE = call("project_write", path="result.py", content="value = 1")
BAD = call("project_write", path="result.py", content=MARK, invented=True)


def drive(monkeypatch, seq, *, cap=18, changed=True):
    journal, requests = [], []
    head = "base"

    def rpc(self, kind, args):
        nonlocal head
        if kind == "head":
            return {"head": head}
        journal.append((kind, args))
        if changed and kind == "project_write":
            head = "v1"
        return {"head": head, "output": "ok", "exit": 0, "timed_out": False}

    def send(payload, timeout):
        assert MARK not in json.dumps(payload)
        n = len(requests)
        requests.append(payload)
        assert n < len(seq) + 4
        if n >= len(seq):
            return {"choices": [{"message": {"content": "Saved."}, "finish_reason": "stop"}]}
        batch = seq[n] if isinstance(seq[n],list) else [seq[n]]
        return {"choices": [{"message": {"tool_calls": batch}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    out = cli.session("Implement the result in result.py.", model="fixture", effort="high", prefix=[],
                      max_steps=cap, transport=send)
    assert MARK not in json.dumps([journal,out])
    return [k for k, _ in journal], requests, out


@pytest.mark.parametrize("bad", [BAD, call("project_edit", path="result.py", edits=MARK),
                                 call("project_run", command="pwd", other=MARK)])
def test_resume_on_one_fresh_read_after_two_single_rejections(monkeypatch,bad):
    done, req, out = drive(monkeypatch,[SAVE,bad,bad,READ,READ])
    assert done == ["project_write","project_read","project_read"]
    assert req[2]["parallel_tool_calls"] is False
    assert req[3]["parallel_tool_calls"] is False
    tool, = req[3]["tools"]
    assert tool["function"]["name"] == "project_read"
    assert set(tool["function"]["parameters"]["properties"]) == {"path"}
    assert len(req[4]["tools"]) > 1
    assert out["work_counters"]["checkpoint_read"] == 1


@pytest.mark.parametrize("next_step", [RUN,SAVE,[RUN,READ],[READ,READ],BAD,call("project_read", path="result.py", start=1)])
def test_never_execute_a_different_action_or_reuse_rejected_arguments(monkeypatch,next_step):
    done, req, out = drive(monkeypatch,[SAVE,BAD,BAD,next_step])
    assert done == ["project_write"] and len(req)==4 and out["stop"]=="empty_output"


@pytest.mark.parametrize("seq,changed", [([BAD,BAD],True),([SAVE,BAD,BAD],False),([SAVE,[BAD,READ],BAD],True),
                                         ([SAVE,BAD,call("project_run", bad=MARK)],True)])
def test_no_extra_call_before_a_save_or_for_mixed_or_different_batches(monkeypatch,seq,changed):
    done, req, out = drive(monkeypatch,seq+[READ],changed=changed)
    assert "project_read" not in done and len(req)==len(seq) and out["stop"]=="empty_output"


def test_recovery_is_once_per_task_and_subject_to_step_limit(monkeypatch):
    done, req, out = drive(monkeypatch,[SAVE,BAD,BAD,READ,BAD,BAD,READ])
    assert done==["project_write","project_read"] and len(req)==6 and out["stop"]=="empty_output"
    done, req, out = drive(monkeypatch,[SAVE,BAD,BAD,READ],cap=3)
    # The ordinary text-only closeout can consume one final inference but no tools.
    assert done==["project_write"] and len(req)==4 and "tools" not in req[-1] and out["stop"]=="budget"
