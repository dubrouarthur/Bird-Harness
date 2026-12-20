"""A before/after alert must not expand the automatic execution policy."""
import pytest

from birds.canvas import work_evidence as checks


def record(p, status, cmd="pytest -q", directory="", text=None, **extra):
    if text is None:
        text = "1 passed in 0.01s" if status == 0 else "1 failed in 0.01s"
    args = {"command":cmd,"directory":directory}
    r = dict(head=p["head"], **args, complete=True, ok=status==0, exit=status)
    r.update(extra)
    checks.observe(p,args,r,text)
    return r


def project(**kw):
    p = {"head":"v0","made":[]}
    record(p,0,**kw)
    p.update(head="v1",made=["v1"])
    return p


def test_suite_alert_survives_other_success_until_exact_retest():
    p = project()
    assert record(p,1).get("regression")
    record(p,0,"pytest -q tests/test_light.py")
    assert "régression possible" in checks.summary(p,"v1","fr")
    assert "possible regression" in checks.summary(p,"v1","en")
    record(p,0)
    assert not checks.summary(p,"v1","en")


@pytest.mark.parametrize("kwargs",[
    dict(directory="other"),dict(cmd="pytest -x"),dict(text="no tests ran"),dict(complete=False),dict(ok=True),
    dict(changed_during_run=True),dict(unverified=True),dict(empty_suite=True),dict(background=True),dict(timed_out=True),
    dict(head="other"),dict(exit=0),dict(exit=-9),dict(cmd="pytest -q | cat"),dict(exit=True)])
def test_no_claim_when_uncertain(kwargs):
    p=project()
    assert not record(p,1,**kwargs).get("regression")


@pytest.mark.parametrize("kwargs",[dict(text=""),dict(text="1 skipped in 0.03s"),dict(timed_out=True),
                                   dict(text="no tests ran"),dict(complete=False),dict(unverified=True),
                                   dict(changed_during_run=True),dict(exit=True)])
def test_no_claim_if_baseline_not_proven(kwargs):
    assert not record(project(**kwargs),1).get("regression")


def test_same_version_does_not_prove_a_regression():
    p = project()
    p.update(head="v0",made=[])
    assert not record(p,1).get("regression")
    p.update(head="v2",made=["v2"])
    assert not record(p,1).get("regression")


def test_fifth_suite_alert_stays_visible_without_reordering_the_ledger():
    p = {"head":"before", "made":[]}
    for path in ["a","b","c","d","e"]:
        record(p,0,directory=path)
    p.update(head="after",made=["after"])
    record(p,1,directory="e")
    initial = checks.pending(p,"after")
    assert initial[-1].get("regression")
    assert "régression possible" in checks.summary(p,"after","fr")
    assert checks.pending(p,"after") == initial
