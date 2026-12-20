"""A stalled supervised repository can receive one accurate no-progress warning."""
from copy import deepcopy

import pytest

from birds.canvas import work_evidence as evidence


def sample():
    project=dict(head="v1",made=["v1"],last_run={
        "head":"v1","command":"python3 -m unittest -q","ok":True,"complete":True,"exit":0
    },check_evidence={"entry":{"head":"v1","confirmed_summary":True,"status":"ok"}})
    mem=dict(files={"secret-name.py":"edit"})
    return project,mem


@pytest.mark.parametrize("flag",["steer_seen","steer_pending","partial","resuming_empty","delivered_at_limit","review_nudged"])
def test_blocked_before_inspecting(flag):
    pr,m=sample()
    m[flag]=True
    assert not evidence.review_stalled_change(pr,m,lambda *_:pytest.fail("receipt not eligible"))


@pytest.mark.parametrize("delta",[{"made":[]},{"head":"other"},{"made":["other"]},{"check_overflow":True},
                                  {"script_diagnostic":True}])
def test_unknown_head_or_unbounded_state(delta):
    pr,m=sample()
    assert not evidence.review_stalled_change({**pr,**delta},m,lambda *_:pytest.fail("no inspection"))


@pytest.mark.parametrize("result",[False,0,1,None,"yes",{},{"status":"dirty"}])
def test_requires_positive_host_receipt(result):
    pr,m=sample()
    assert not evidence.review_stalled_change(pr,m,lambda *_:result)
    assert not m.get("review_nudged")


@pytest.mark.parametrize("scenario,signal",[
    ("ok","Review git diff against each requirement"),
    ("no-summary","No complete passing test"),
    ("bad","A check failed"),
    ("stale","Earlier results predate"),
    ("stale-and-bad","A check failed"),
    ("unverified","No complete passing test"),
    ("unrelated","No complete passing test"),
    ("empty","No complete passing test"),
])
def test_most_important_gap_is_given_once(scenario,signal):
    pr,m=sample()
    c=pr["check_evidence"]
    if "stale" in scenario:c["previous"]=dict(head="v0",status="ok")
    if "bad" in scenario:c["entry"]["status"]="failed"
    if scenario=="unverified":pr["last_run"]["unverified"]=True
    if scenario=="unrelated":pr["last_run"]["head"]="v0"
    if scenario=="empty":c.clear()
    if scenario=="no-summary":c["entry"]["confirmed_summary"]=False
    original=deepcopy(pr)
    calls=[]
    def host(head,paths):
        calls.append((head,paths))
        return True
    text=evidence.review_stalled_change(pr,m,host)
    assert signal in text and "secret-name.py" not in text
    assert ("git add" in text)==(scenario=="ok")
    assert not evidence.review_stalled_change(pr,m,host)
    assert pr==original and calls==[("v1",("secret-name.py",))]
