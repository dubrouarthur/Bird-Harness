"""Simulated host clock, responses and Git receipts. No provider or shell."""
from unittest.mock import patch

import pytest

from birds import standalone as b
from birds.canvas import work, work_evidence as rules

MARK = "Host time remaining at this check:"
TEST = "pytest -q"
COMMIT = "git commit -m repair -- fixture.py"


@pytest.mark.parametrize("invalid", [True, False, None, "99", 0, -1, 1, 10**400, {}, float("inf"), float("nan")])
def test_bad_deadlines_are_inert(invalid):
    clock = rules.DeliveryClock(1, invalid)
    assert not clock.due(2)
    assert not clock.reminder(2, {}, rules.NO_LOCAL_COMMIT)


def test_two_fresh_observations_only():
    clock = rules.DeliveryClock(0, 1000)
    assert not any(clock.due(s) for s in range(1, 667))
    assert clock.due(667) and "332 seconds" in clock.reminder(668, {}, rules.NO_LOCAL_COMMIT)
    assert not any(clock.due(s) for s in range(668, 900))
    assert clock.due(900) and not clock.due(901)
    assert not clock.reminder(1000, {}, rules.NO_LOCAL_COMMIT)
    assert not clock.due(9000)


def test_latency_uses_whole_steps_and_never_extends_a_session():
    slow = rules.DeliveryClock(0, 1000)
    assert [t for t in range(50, 1000, 50) if slow.due(t)] == [500, 750]
    jump = rules.DeliveryClock(0, 1000)
    assert jump.due(971)
    assert not jump.due(970) and not jump.due(990)
    spike = rules.DeliveryClock(0, 1000)
    assert not any(spike.due(t) for t in [10, 20, 30, 40, 50, 60, 70, 600])


def test_sanitized_evidence_and_unavailable_receipt():
    clock = rules.DeliveryClock(0, 100)
    clock.due(70)
    project = {"head":"r", "made":["r"]}
    assert not clock.reminder(75, project, "")
    assert "secret" not in clock.reminder(75, project, "secret")
    assert "discrepancy" in clock.reminder(75, project, "secret")
    assert "verify a requested behavior" in clock.reminder(75, project, rules.NO_LOCAL_COMMIT)
    project["check_evidence"] = {"x":{"status":"ok","head":"old","confirmed_summary":True}}
    assert "unresolved" in clock.reminder(75, project, rules.NO_LOCAL_COMMIT)


def simulate(actions, elapsed, *, deadline=1000, mode="", capture=None):
    """Script the same actions for treatment and reference."""
    prompts, commands, receipts = [], [], []
    now = [0]
    state = {"revision":"r0", "committed":"r0"}
    original = work.Loop.run
    task = "Fix it and commit your changes." if mode != "read" else "Inspect the project."

    def run(self, *args, **kwargs):
        self.clock = lambda: now[0]
        if mode in ("tainted", "ask_runs"):
            setattr(self.policy, mode, True)
            self.agent.confirm = lambda *a, **k: False
        if mode == "page":
            self.extra["page"] = True
        out = original(self, *args, **kwargs)
        assert all(MARK not in (m.get("content") or "") for m in args[0])
        return out

    def rpc(self, kind, args):
        head = state["revision"]
        if kind == "head":
            return {"head": head}
        if kind == "git_receipt":
            receipts.append(now[0])
            changed = state["committed"] != "r0"
            if mode == "slowreceipt" and now[0] >= 800:
                now[0] += 300
            return dict(head=head, status="clean" if head == state["committed"] else "dirty",
                        oid=("b" if changed else "a")*40, changed=changed, branch="main")
        if kind == "project_write":
            state["revision"] = "r1"
            return dict(head="r1",output="Saved.")
        if kind == "project_read":
            return dict(head=head, output=f"Total lines: 1\n1: def sample_{args['path'].split('.')[0]}(): return True")
        assert kind == "project_run"
        cmd = args["command"]
        commands.append(cmd)
        if cmd == COMMIT:
            assert actions[len(prompts)-1] == COMMIT
            state["committed"] = head
        bad = cmd == TEST and mode == "red"
        return dict(head=head,exit=int(bad),timed_out=False,
                    output=("1 failed in 0.1s" if bad else "1 passed in 0.1s") if cmd==TEST else "ok")

    def send(payload, timeout):
        assert timeout is None and payload["max_tokens"] == 393216 and payload["reasoning_effort"] == "high"
        idx = len(prompts)
        assert idx <= len(actions) + 4
        if capture:
            capture(payload,now[0])
        prompts.append(payload["messages"])
        action = actions[idx] if idx < len(actions) else "done"
        now[0] += elapsed[idx] if idx < len(elapsed) else 0
        if action == "done":
            return dict(choices=[dict(message={"content":"Stopped."},finish_reason="stop")])
        if action == "edit":
            name, args = "project_write", dict(path="fixture.py",content="r1")
        elif action == "read":
            name, args = "project_read", dict(path=f"unit_{idx}.py")
        else:
            name, args = "project_run", dict(command=action)
        call = dict(type="function",id=f"c{idx}",function=dict(name=name,arguments=args))
        return dict(choices=[dict(message={"tool_calls":[call]},finish_reason="tool_calls")])

    kw = dict(delivery_deadline=deadline) if deadline is not None else {}
    with patch.object(work.Loop, "run", run), patch.object(b.Project, "rpc", rpc):
        result = b.session(task, transport=send, model="fixture", effort="high", prefix=[],
                           context_window=1048576, max_output_tokens=393216, external_limits=True, **kw)
    notes = []
    for n, rows in enumerate(prompts):
        reminders = [m for m in rows if MARK in (m.get("content") or "")]
        if reminders:
            assert len(reminders) == 1 and reminders[0]["role"] == "user"
            notes.append((n, reminders[0]["content"]))
    return result, commands, receipts, notes


def test_reminder_uses_real_wall_progress_without_changing_actions():
    actions=["edit", TEST, "read", "read", COMMIT, "done"]
    elapsed=[50,650,40,170,10,5]
    a = simulate(actions, elapsed, deadline=None)
    b = simulate(actions, elapsed)
    assert a[1] == b[1] == [TEST, COMMIT] and a[0]["stop"] == b[0]["stop"] == "answer"
    assert not b[0]["outstanding"] and not a[3]
    assert [i for i, text in b[3]] == [2,4]
    assert "300 seconds" in b[3][0][1] and "90 seconds" in b[3][1][1]
    assert "If ready" in b[3][0][1] and b[2].count(700) == 1


@pytest.mark.parametrize("mode", ["read", "tainted", "ask_runs", "page", "slowreceipt"])
def test_warnings_do_not_cross_permission_or_time_boundaries(mode):
    _, commands, _, notes = simulate(["read"]*3, [940,40,5], mode=mode)
    assert not commands and not notes


def test_never_commit_or_suppress_missing_verdict():
    actions=["edit",TEST,"read","read","done"]
    result, commands, receipts, notes = simulate(actions,[50,650,40,170,20])
    assert commands == [TEST] and notes and result["outstanding"]
    assert notes[-1][0] == 4


def test_failed_checks_are_not_ready():
    _, commands, _, notes = simulate(["edit",TEST,"read","read","done"],[50,650,40,170,20],mode="red")
    assert COMMIT not in commands and notes
    assert all("unresolved" in text and "If ready" not in text for _, text in notes)


def test_no_repeat_when_the_requested_commit_exists():
    result, commands, _, notes = simulate(["edit",TEST,COMMIT,"read","done"],[40,50,660,165,10])
    assert commands == [TEST, COMMIT] and not result["outstanding"] and not notes
