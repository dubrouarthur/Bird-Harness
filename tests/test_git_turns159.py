"""One proposal is not an observation. Neither is a suggestion a successful test."""

import pytest
from birds import standalone
from birds.canvas.git_turns import GitTurns, FIX, READY, SCOPE, LOOP, VERIFY


def advice(loop, **kw):
    state = dict(head="a", edited=False, failed=False, verified=False,
                 need_test=True, fresh_run=False, pending=None)
    state.update(kw)
    return loop.advice(**state)


def test_one_turn_per_group_and_changed_evidence():
    loop = GitTurns()
    for i, result in enumerate("abcd"):
        loop.observe(i, ("read", "path"), ("stable", result), head="a", changed=False)
        assert not advice(loop)
    for i in range(4, 7):
        loop.observe(i, ("read", "path"), ("stable", "d"), head="a", changed=False)
    assert advice(loop) == LOOP
    assert not advice(loop)
    for i in range(7, 11):
        loop.observe(i, ("read",), ("d",), head="a", changed=i == 8)
    assert not advice(loop)
    loop.rejected()
    loop.observe(11, ("read",), ("d",), head="a", changed=False)
    assert not advice(loop)


def test_different_failed_commands_are_not_an_assertion():
    loop = GitTurns()
    for i in range(3):
        loop.observe(i, ("run",), ("error:" + str(i),), head="a", changed=False, failed=True)
    assert advice(loop) == SCOPE
    for i in range(3, 6):
        loop.observe(i, ("run",), ("error:exit",), head="a", changed=False, failed=True)
    assert advice(loop, failed=True) == FIX
    assert loop.counts["turn_errors"] == 1


@pytest.mark.parametrize("dirty", [True, False, None, "after_commit"])
def test_delivery_once_only_on_fresh_verified_pending_change(dirty):
    loop, probes = GitTurns(), []

    def pending(head):
        probes.append(head)
        return dirty

    loop.observe(1, ("save",), ("ok",), head="a", changed=True, edited=True)
    kw = dict(edited=True, verified=True, pending=pending, fresh_run=True)
    assert not advice(loop, **kw, head="b")
    assert not advice(loop, **kw, failed=True)
    assert not advice(loop, **{**kw, "fresh_run": False})
    assert not probes
    assert advice(loop, **kw) == (READY if dirty is True else "")
    assert not advice(loop, **kw)
    assert probes == ["a"]


def test_read_checkpoint_resets_on_write():
    loop = GitTurns()
    for i in range(8):
        loop.observe(i, ("read",), (str(i),), head="a", changed=False, edited=i == 3)
        assert advice(loop, edited=True) == (VERIFY if i == 7 else "")


def test_refusals_separate_from_observations_and_scoped():
    loop = GitTurns()
    def note(i, h="a", failed=False):
        return loop.refusal_note(i, head=h, edited=True, pending=lambda _: True, assertion=failed)
    assert not note(1)
    assert not note(8)
    assert not note(9, "b")
    assert "outside a local commit" in note(10, "b")
    assert not note(11, "b")
    loop.observe(12, ("write",), ("saved",), head="c", changed=True)
    assert not note(13, "c")
    assert note(14, "c", True) == FIX
    assert loop.counts["turn_observed"] == 1


@pytest.mark.parametrize("kw,err", [
    (dict(direct_git=1), TypeError),
    (dict(direct_git=True), ValueError),
    (dict(direct_git=True, external_limits=True, hybrid_router=lambda _: None), ValueError),
])
def test_host_flag(kw, err):
    with pytest.raises(err, match="direct_git"):
        standalone.session("Commit.", model="fixture", effort="high", prefix=["mock"], transport=None, **kw)


def run(monkeypatch, cmds, *, direct=True, reason="length", task="Fix lib.py. Run tests and commit."):
    observed, sent = [], []
    head = "r0"

    def rpc(self, name, args):
        nonlocal head
        if name == "head":
            return {"head": head}
        if name == "git_receipt":
            return dict(head=head, status="clean" if head == "r0" else "dirty",
                        oid="a" * 40, branch="main", changed=False)
        observed.append(name)
        if name == "project_write":
            head = "r1"
            return dict(head=head, output="Saved.")
        if name == "project_read":
            return dict(head=head, output="Total lines: 1\n1: sample\n")
        assert name == "project_run"
        return dict(head=head, output="main\n", exit=0, timed_out=False)

    def send(payload, timeout):
        i = len(sent)
        sent.append(payload["messages"][-1].get("content", ""))
        if i >= len(cmds) or not cmds[i]:
            return {"choices": [{"finish_reason": reason, "message": {"content": ""}}]}
        name, args = cmds[i]
        fn = {"id": f"x{i}", "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": [fn]}}]}

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session(task, model="fixture", effort="high", prefix=["isolated"],
                                external_limits=True, direct_git=direct, transport=send)
    return result, observed, sent


READ = ("project_read", {"path": "lib.py"})
WRITE = ("project_write", {"path": "lib.py", "content": "sample = True"})
STATUS = ("project_run", {"command": "git status --short"})


def test_empty_retry_before_edit_only(monkeypatch):
    legacy, old, _ = run(monkeypatch, [READ], direct=False)
    result, observed, prompts = run(monkeypatch, [READ])
    counts = result["work_counters"]
    assert observed == old == ["project_read"]
    assert counts["core159"] == counts["turn_observed"] == 1
    assert counts["turn_repair"] == 2
    assert result["provider_requests"] == legacy["provider_requests"] + 1 == 4
    assert "Cut off again" in prompts[-1]
    assert result["stop"] == "empty_output"
    assert "core159" not in legacy["work_counters"]


@pytest.mark.parametrize("actions,reason", [([WRITE], "length"), ([READ], "think_budget")])
def test_no_extra_retry_after_edit_or_other_finish(monkeypatch, actions, reason):
    result, observed, _ = run(monkeypatch, actions, reason=reason)
    assert len(observed) == 1
    assert result["stop"] == "empty_output" and result["provider_requests"] == 3


def test_no_dispatch_of_duplicate_run(monkeypatch):
    result, observed, prompts = run(monkeypatch, [STATUS] * 5)
    counts = result["work_counters"]
    assert observed == ["project_run"] * 2
    assert counts["turn_observed"] == 2
    assert counts["turn_declined"] == counts["refused_repeat"] == 3
    assert counts["turn_blocked"] == 1
    assert sum("Two repeated commands" in p for p in prompts) == 1
