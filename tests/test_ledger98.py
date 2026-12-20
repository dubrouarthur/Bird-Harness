"""High-cardinality test selections must not erase the last regression."""
import hashlib
import json

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as evidence


def record(p, index, *, long=True, cwd="", code=0, **extra):
    args = {"directory": cwd, "command": f"pytest t{index}.py"}
    receipt = {**args, "head": p["head"], "complete": True, "ok": not code, "exit": code, **extra}
    evidence.observe(p, args, receipt, "private fixture\n1 passed in 0.1s", long_repository=long)
    p["last_run"] = receipt


def ledger(count):
    p = {"head": "current"}
    for i in range(count):
        record(p, i)
    return p


@pytest.mark.parametrize("flag", [False, "true", 1, None])
def test_extended_storage_only_from_the_host(flag):
    p = ledger(12)
    record(p, 12, long=flag)
    assert p["check_overflow"] and len(p["check_evidence"]) == 12
    record(p, 12)
    assert p["check_overflow"] and not evidence.current_test(p, "current")


def test_late_failure_and_exact_repair():
    p = ledger(40)
    assert evidence.current_test(p, "current")
    record(p, 39, code=1)
    record(p, 39, cwd="other")
    record(p, 40)
    assert not evidence.current_test(p, "current")
    assert "failed" in evidence.summary(p, "current", "en")
    record(p, 39)
    assert evidence.current_test(p, "current")
    assert len(evidence.pending(p, "new")) == 42


@pytest.mark.parametrize("flags", [{"unverified": True}, {"timed_out": True},
                                  {"complete": False}, {"changed_during_run": True}, {"exit": True}])
def test_lost_late_receipt_revokes_pass(flags):
    p = ledger(40)
    record(p, 39, **flags)
    assert len(evidence.pending(p, "current")) == 1
    assert not evidence.current_test(p, "current")


def test_metadata_only_after_twelve_even_on_replacement_or_handoff():
    p = ledger(40)
    record(p, 39, code=1)
    p = json.loads(json.dumps(p))
    record(p, 39)
    assert len(p["check_evidence"]) == 40
    rows = list(p["check_evidence"].values())
    assert all(r.get("command") for r in rows[:12])
    assert all(r.get("no_replay") and "command" not in r and "directory" not in r for r in rows[12:])
    assert "private fixture" not in json.dumps(rows)
    p["head"] = "new"
    for i in range(12):
        record(p, i)
    assert len(evidence.pending(p, "new")) == 28
    assert not evidence.retry(p, "new", subdirectories=True)


def test_overflow_is_bounded_and_stays_visible():
    p = ledger(evidence.REPOSITORY_CHECKS)
    record(p, 0, code=1)
    record(p, evidence.REPOSITORY_CHECKS)
    assert len(p["check_evidence"]) == evidence.REPOSITORY_CHECKS
    assert "failed" in evidence.summary(p, "current", "en")
    record(p, 0)
    assert "incomplete tracking" in evidence.summary(p, "current", "en")
    assert not evidence.current_test(p, "current")


@pytest.mark.parametrize("branch,tracked,overflow", [("main", 16, 0), ("absent", 12, 1)])
def test_end_to_end_repository_scope(monkeypatch, branch, tracked, overflow):
    oid = "a"*40
    ref = hashlib.sha256(b"main").hexdigest()
    commands = []
    writes = []
    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "before"}
        if kind == "git_receipt":
            return dict(head="before", status="clean", oid=oid, branch="main",
                        ref=ref, branches={ref: oid}, changed=False)
        if kind == "project_write":
            writes.append(len(commands))
            return dict(head=f"rev{len(writes)}", output="Saved")
        assert kind == "project_run"
        commands.append(args["command"])
        return dict(head=f"rev{len(writes)}", output=f"Running {commands[-1]}\n{len(commands)} passed in 0.1s", exit=0, timed_out=False)
    turns = iter(range(40))
    def send(payload, timeout):
        next(turns)
        i = len(commands)
        if i < 16 and i % 4 == 0 and i not in writes and payload.get("tools"):
            call = dict(type="function", id=f"w{i}", function=dict(name="project_write",
                        arguments={"path":f"src/t{i}.py", "content":"x = 1\n"}))
            return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])
        if i >= 16 or not payload.get("tools"):
            return dict(choices=[dict(message=dict(content="Review."), finish_reason="stop")])
        call = dict(type="function", id=f"op{i}", function=dict(name="project_run",
                    arguments={"command": f"npm test t{i}.js"}))
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])
    monkeypatch.setattr(cli.Project, "rpc", rpc)
    out = cli.session(f"Fix calc on a new branch from {branch} and commit your changes.",
                      model="fixture", effort="high", transport=send, external_limits=True, prefix=["env"])
    assert commands == [f"npm test t{i}.js" for i in range(16)]
    counters = out["work_counters"]
    assert counters["tracked_checks"] == tracked and counters["check_overflow"] == overflow
    assert counters["stale_checks"] == 12 and counters["failed_here"] == 0
    assert out["outstanding"]  # no commit or retest after edits
