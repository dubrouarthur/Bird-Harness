from types import SimpleNamespace as Obj

import pytest

from birds.harness.h166.host import ProjectTurn


def call(name, **args):
    return {"name": name, "arguments": args}


def result(c, decision="allow"):
    return Obj(tool=c["name"], decision=decision, error=None, flags=[])


@pytest.mark.parametrize("name", ["project_read", "project_edit", "project_run", "todo_write", "check_page"])
def test_exactly_one_result_per_action(name):
    totals = {}
    turn = ProjectTurn(totals)
    actions = [call(name, value="private-data"), call(name, value="private-data")]
    assert turn.begin(actions, 2) == actions
    for c in reversed(actions):
        turn.observe(c, result(c))
    assert turn.commit()
    assert totals == {"actions": 2, "returned": 2, "repeated": 1}


def test_duplicate_ids_refuse_whole_batch():
    turn = ProjectTurn({})
    actions = [dict(call("project_run"), id="a"), dict(call("project_edit"), id="a")]
    assert turn.begin(actions, 1) == []
    assert turn.invalid


def test_terminal_barrier_no_trailing_writes():
    turn = ProjectTurn({})
    assert not turn.begin([call("finish"), call("project_edit")], 1)
    assert turn.invalid


def test_queued_writes_are_never_retried_on_mismatch():
    turn = ProjectTurn({})
    c, = turn.begin([call("project_edit")], 4)
    turn.observe(c, result(call("project_read")))
    assert not turn.commit()


def test_missing_and_duplicate():
    turn = ProjectTurn({})
    turn.begin([call("project_run")], 1)
    assert not turn.commit()
    turn = ProjectTurn({})
    c, = turn.begin([call("project_edit")], 1)
    turn.observe(c, result(c))
    turn.observe(c, result(c))
    assert not turn.commit()


def test_mixed_dispatch_refusal_and_paused_tail():
    state = {}
    turn = ProjectTurn(state)
    a, b = turn.begin([call("project_read"), call("project_run")], 2)
    turn.skipped(a)
    # Only b is saved by the signed queue. The new worker never receives a.
    next_turn = ProjectTurn(state)
    c, = next_turn.begin([b.copy()], 2)
    next_turn.observe(c, result(c, "confirmed"))
    assert next_turn.commit()
    assert state["returned"] == 1


@pytest.mark.parametrize("detail", [{"exit": 2}, {"timed_out": True}, {"failed": True}])
def test_failed_receipt_blocks_finish(detail):
    turn = ProjectTurn({})
    a, b = turn.begin([call("project_run"), call("finish")], 3)
    turn.observe(a, result(a), receipt=detail)
    turn.observe(b, result(b))
    assert turn.commit()
    assert turn.failed and not turn.state.finished


def test_refusal_is_not_a_success():
    turn = ProjectTurn({})
    c, = turn.begin([call("project_write")], 2)
    turn.skipped(c)
    assert turn.commit() and turn.failed
    assert turn.counts["blocked"] == 1
