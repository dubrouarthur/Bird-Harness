"""Coverage prompts can never grant tool access, change a status or imply completeness."""
from copy import deepcopy

import pytest

from birds.canvas import work_evidence as ev
from birds.canvas.work import check_line


def record(pr, cmd="pytest -q", out="2 passed in 0.1s", cwd="", **delta):
    receipt = {"head":pr["head"], "command":cmd, "directory":cwd, "complete":True,
               "ok":True, "exit":0, **delta}
    pr["last_run"] = receipt
    ev.observe(pr, dict(command=cmd, directory=cwd), receipt, out)


def pair(cmd="pytest -q", out="2 passed in 0.1s", out2=None, delta=None):
    pr = {"head":"original"}
    record(pr, cmd, out)
    pr.update(head="new",made=["new"])
    record(pr, cmd, out2 if out2 is not None else out, **(delta or {}))
    return pr


def node(n,prefix="#"):
    return "\n".join(f"{prefix} {k} {n if k in ('pass','tests') else 0}"
                     for k in "tests suites pass fail cancelled skipped todo".split())+f"\n{prefix} duration_ms 23.42"


@pytest.mark.parametrize("cmd,out", [
    ("pytest -q","exit 0\n..\n2 passed in 0.01s\n"),
    ("python3 -m pytest","===== 2 passed, 1 warning in 0.1s =====\n[exit code 0]"),
    ("python -m unittest","..\nRan 2 tests in 0.002s\n\nOK\n"),
    ("python3 -m unittest -q test_fee","Ran 1 test in 0.1s\r\n\r\nOK\r\n"),
    ("node --test",node(4)), ("node --test",node(2,"ℹ"))])
def test_same_green(cmd,out):
    p = pair(cmd, out)
    before = deepcopy(p)
    m = {}
    text = ev.contrast_prompt(p,m,"en")
    assert "For each requested behavior" in text and "already passed" in text
    assert "réussissaient déjà" in check_line(p,"fr")
    assert not ev.contrast_prompt(p,m,"en")
    assert p == before and not ev.summary(p,"new","en") and not ev.pending(p,"new")
    assert "test_fee" not in text and "passed in" not in str(p)
    p["last_run"].update(command="git status")
    assert "already passed" in ev.contrast_note(p,"en")
    p["head"]="newer"
    assert not ev.contrast_note(p,"en")


def test_missing_evidence_can_never_unlock_a_command():
    p = pair()
    p["last_run"].update(command="git status",exit=1,ok=False)
    assert not ev.contrast_note(p,"en")
    p = pair()
    record(p, "pytest -q extra", "1 passed in 0.01s")
    assert not ev.contrast_note(p,"en")
    record(p, "pytest -q extra", "1 failed in 0.01s",ok=False,exit=1)
    assert ev.pending(p,"new") and not ev.contrast_note(p,"en")


@pytest.mark.parametrize("cmd,first,last", [
    ("python3 -m unittest","Ran 30 tests in 0.02s\n\nOK","Ran 1 test in 0.01s\n\nOK"),
    ("pytest", "30 passed in 0.02s", "1 passed in 0.001s"),
    ("node --test",node(30),node(1))])
def test_discovery_changes(cmd,first,last):
    p = pair(cmd,first,last)
    record(p,"pytest -q other")
    assert "1 passing test, down from 30" in ev.contrast_note(p,"en")
    assert "contre 30" in ev.contrast_prompt(p,{},"fr")
    assert not ev.contrast_note(pair(cmd,last,first),"en")


@pytest.mark.parametrize("delta", [
    {"truncated":True},{"omitted":True},{"background":True},{"unverified":True},
    {"changed_during_run":True},{"exit":False},{"exit":1},{"complete":False},{"ok":False},
    {"head":"other"},{"error":"err"},{"timed_out":True},{"clipped":True},{"empty_suite":True},
    {"suite_issue":"skipped"},{"cwd":"other"}])
def test_refuse_uncertain(delta):
    assert not ev.contrast_note(pair(delta=delta),"en")


@pytest.mark.parametrize("cmd,out", [
    ("pytest -q","4 passed in 0.1s\n2 passed in 0.2s"),
    ("pytest -q","2 passed, 1 skipped in 0.2s"),
    ("pytest -q","2 passed in 0.2s\nextra"),
    ("pytest -q","x"*8200+"\n2 passed in 0.1s"),
    ("pytest -q","2 passed, 1 xfailed in 0.1s"),
    ("pytest","3"*800+" passed in 0.1s"),
    ("python -m unittest","Ran 3 tests in 0.1s\n\nOK (skipped=1)"),
    ("python -m unittest","Ran 2 tests in 0.1s\n\nOK\nRan 3 tests in 0.1s\n\nOK"),
    ("node --test",node(3).replace("# tests 3","# tests 4")),
    ("node --test",node(3).replace("# fail 0","# fail 1")),
    ("node --test",node(3).replace("# skipped 0","# skipped 1")),
    ("node --test",node(3)+"\n# pass 3"),
    ("node --test","# pass 3"),
    ("env MODE=verbose pytest","2 passed in 0.1s"),
    ("cd src && pytest","2 passed in 0.1s"),("pytest || true","2 passed in 0.1s")])
def test_malformed_reports(cmd,out):
    assert not ev.contrast_note(pair(cmd,out),"en")


def test_prior_turn_and_pending():
    p = {"head":"original"}
    record(p)
    new = dict(head="new", made=["new"],check_evidence=deepcopy(p["check_evidence"]))
    record(new)
    assert not ev.contrast_note(new,"en")
    p.update(head="new",made=["new"])
    record(p,out="1 failed in 0.1s",exit=1,ok=False)
    assert "regression" in ev.summary(p,"new","en")
    assert not ev.contrast_note(p,"en")
    record(p)
    assert ev.contrast_note(p,"en")
    p.update(check_overflow=True)
    assert not ev.contrast_note(p,"en")
