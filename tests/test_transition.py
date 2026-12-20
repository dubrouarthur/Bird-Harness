from copy import deepcopy

import pytest
from birds.canvas import work_evidence as ev


def snapshot(command="pytest -q"):
    return dict(head="aa", made=["aa"],
                last_run=dict(head="aa", command=command, ok=True, exit=0, complete=True),
                check_evidence={"k":dict(status="ok", head="aa", confirmed_summary=True)})


@pytest.mark.parametrize("key", ["background", "unverified", "timed_out", "suite_issue",
                                "changed_during_run", "empty_suite", "error", "complete", "exit", "ok"])
def test_ambiguous(key):
    pr = snapshot("git add -- file")
    pr["last_run"][key] = False if key in ("complete", "ok") else True
    m = {}
    assert not ev.repo_transition(pr, m)
    assert not m


@pytest.mark.parametrize("delta", [dict(head="bb"),dict(made=[]),dict(made=["new"]),dict(check_overflow=True),
                                   dict(script_diagnostic=True),dict(check_evidence={}),dict(last_run={})])
def test_requires_fresh_test(delta):
    assert not ev.repo_transition({**snapshot(), **delta}, {})


def test_distinct_phases_are_bounded_and_do_not_include_untrusted_data():
    mem = {}
    for idx, head in enumerate(["aa", "bb", "cc"]):
        for cmd, label in [("pytest -q", "Review git diff"), ("git status --short","git add -- PATHS"),
                           ("git add -- do_not_copy","separate git commit")]:
            pr = snapshot(cmd)
            pr["head"] = pr["last_run"]["head"] = pr["check_evidence"]["k"]["head"] = head
            pr["made"] = [head]
            prev = deepcopy(pr)
            msg = ev.repo_transition(pr, mem)
            if idx < 2:
                assert label in msg
            else:
                assert not msg
            assert not ev.repo_transition(pr, mem)
            assert pr == prev
            assert "do_not_copy" not in msg+str(mem)
        assert "git add" not in ev.repo_transition(snapshot("git commit -m done -- file"), {})
    assert sorted(mem["repo_transitions"]) == ["scope", "stage", "verified"]


def test_no_green_message_on_stale_or_red():
    pr = snapshot("git diff")
    pr["check_evidence"]["old"] = dict(head="old", status="ok")
    mem = {}
    assert "older files" in ev.repo_transition(pr, mem)
    pr["check_evidence"]["old"].update(head="aa",status="failed")
    assert "failed" in ev.repo_transition(pr, mem)
    pr["check_evidence"]["old"].update(status="unknown")
    assert not ev.repo_transition(pr,mem)
    pr["check_evidence"]["old"].update(status="ok")
    assert "git add -- PATHS" in ev.repo_transition(pr, mem)


def test_focus_prompt_has_priority():
    cmd = "pytest -q tests/test_fee.py::test_cash"
    pr = dict(head="aa",made=["aa"],last_run=dict(head="aa",command=cmd,ok=True,exit=0,complete=True))
    ev.observe(pr, dict(command=cmd), pr["last_run"], "1 passed in 0.03s")
    assert ev.focused_scope(pr,"aa")
    assert not ev.repo_transition(pr,{})


@pytest.mark.parametrize("cmd", ["git add -- x || true", "git add -- ../x", "git add -- x\nfalse",
                                 "git add -- x && git commit -m ok", "git add -- .", "git add -- a;a"])
def test_no_false_staging_notice(cmd):
    assert not ev.repo_transition(snapshot(cmd), {})


@pytest.mark.parametrize("cmd,output,positive", [
    ("python3 -m unittest -q test_capacity", "Ran 2 tests in 0.01s\nFAILED (failures=1)\n", True),
    ("pytest -q", "1 failed, 3 passed in 0.01s", True),
    ("pytest -q", "1 failed in 0.01s", True),
    ("pytest -q", "Error collecting test file", False),
    ("pytest -q", "No module named pytest", False),
    ("pytest -q", "0 failed in 0.02s", False),
    ("python3 -m unittest -q test_a", "FAILED (errors=1)", False),
    ("pytest -q || false", "1 failed in 1s", False),
])
def test_failed_receipt_does_not_attach_to_a_new_revision(cmd,output,positive):
    pr = snapshot(cmd)
    pr.pop("check_evidence")
    r = pr["last_run"]
    r.update(exit=1,ok=False,error=output)
    ev.observe(pr,{"command":cmd},r,output)
    if positive:
        assert "failed" in ev.repo_transition(pr,{})
    for git in ("git add -- a", "git commit -m check -- a"):
        assert ev.current_failure(pr,"aa",{"command":git}) is positive
    assert not ev.current_failure(pr,"aa",{"command":"git status --short"})
    assert not ev.current_failure(pr,"aa",{"command":"git add -- a","directory":"sub"})
    assert not ev.current_failure(pr,"aa",{"command":cmd})
    pr.update(head="new",made=["aa","new"])
    assert not ev.current_failure(pr,"new",{"command":"git add -- a"})
    assert not ev.current_test(pr,"new")
    assert ev.pending(pr,"new")


def test_observed_retry_supersedes_failing_check():
    cmd="pytest -q"
    pr=snapshot(cmd)
    r=pr["last_run"]
    r.update(exit=1,ok=False,error="failure")
    ev.observe(pr,{"command":cmd},r,"1 failed in 0.07s")
    assert ev.current_failure(pr,"aa",{"command":"git add -- a"})
    r.update(exit=0,ok=True,error="")
    ev.observe(pr,{"command":cmd},r,"1 passed in 0.07s")
    assert not ev.current_failure(pr,"aa",{"command":"git add -- a"})
    assert ev.current_test(pr,"aa")
