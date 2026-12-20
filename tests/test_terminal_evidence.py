"""Probe the terminal-only observation path through the real request and permission loop."""
import copy
import string

import pytest

from birds import standalone as cli
from birds.canvas import work, work_evidence as rules


def run(monkeypatch, mode, *, external=True):
    commands, prompts = [], []
    original = work.Loop.run
    head = "r0"

    def start(self, *args, **kwargs):
        if mode in ("tainted", "ask_runs"):
            setattr(self.policy, mode, True)
        if mode == "custom":
            self.policy.runs_idle = (3, 6)
        if mode == "page":
            self.extra["page"] = True
        if mode == "cap":
            self.policy.execs = 8
        return original(self, *args, **kwargs)

    def rpc(self, name, args):
        if name == "head":
            return {"head": head}
        assert name == "project_run"
        commands.append(args["command"])
        suffix = "X" if mode == "repeated" else string.ascii_lowercase[len(commands)]
        result = ("const sample = 'elephant" + suffix + "';\nconst symbol = 'direction" + suffix + "';\n")
        return {"head": head, "exit": int(mode == "failure"), "timed_out": mode == "timeout", "output": result}

    def send(payload, timeout):
        i = len(prompts)
        prompts.append(payload)
        if i >= 16:
            assert i < 21
            return {"choices": [{"message": {"content": "End."}, "finish_reason": "stop"}]}
        cmd = f"cd lib && sed -n '{2*i+1},{2*i+2}p' fixture.js"
        if mode == "unrecognized":
            cmd = f"foo {i}"
        fn = {"name": "project_run", "arguments": {"command": cmd}}
        obj = {"type": "function", "id": f"id{i}", "function": fn}
        return {"choices": [{"message": {"tool_calls": [obj]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    monkeypatch.setattr(work.Loop, "run", start)
    cli.session("Inspect the parser implementation.", transport=send, model="fixture",
                effort="high", prefix=[], max_steps=40, external_limits=external)
    return commands


@pytest.mark.parametrize("mode,limit", [
    ("distinct", 16), ("cap", 8), ("ask_runs", 8), ("tainted", 8), ("page", 8),
    ("custom", 6), ("repeated", 9), ("unrecognized", 8), ("timeout", 8), ("failure", 8),
])
def test_idle_is_not_an_authorization(monkeypatch, mode, limit):
    actual = run(monkeypatch, mode)
    assert len(actual) <= limit
    if mode in ("distinct", "cap", "repeated"):
        assert len(actual) == limit


def test_default_user_limits(monkeypatch):
    assert len(run(monkeypatch, "distinct", external=False)) == 8


@pytest.mark.parametrize("bad", [
    {"complete": False}, {"ok": False}, {"background": True}, {"unverified": True},
    {"timed_out": True}, {"exit": False}, {"exit": 1}, {"head": "other"}, {"error": "diagnostic"},
    {"directory": "other"}, {"changed_during_run": True}, {"empty_suite": True},
])
def test_uncertain_receipt_is_not_progress(bad):
    cmd = "cat file.py"
    p = {"head": "rev", "last_run": {"head": "rev", "ok": True, "complete": True,
                                       "exit": 0, "command": cmd, **bad}}
    before = copy.deepcopy(p)
    out = "exit 0\nlong and useful investigation of source\nadditional check with 10 results"
    assert not rules.terminal_source(p, {}, "rev", {"command": cmd}, out)
    assert before == p


def test_real_coverage_required():
    p = {"head": "rev", "last_run": {"head": "rev", "ok": True, "complete": True, "exit": 0}}
    mem = {}
    def view(a, b):
        cmd = f"sed -n '{a},{b}p' file"
        p["last_run"]["command"] = cmd
        lines = [f"some source text {c} more information" for c in string.ascii_lowercase[a-1:b]]
        return rules.terminal_source(p, mem, "rev", {"command": cmd}, "exit 0\n" + "\n".join(lines))
    assert view(1, 10)
    assert not view(2, 11)
    assert not view(1, 10)
    assert view(15, 20)
    assert "some source" not in repr(mem)


@pytest.mark.parametrize("bad", ["steer_pending", "steer_seen", "partial", "resuming_empty",
                                 "git_after_repair", "delivered_at_limit", "asset_recovery",
                                 "delivery_review", "read_retry_only"])
def test_delivery_never_resurrects_permission(bad):
    project, mem = receipt()
    assert not rules.missing_delivery(project, {**mem, bad: True}, lambda _: pytest.fail("unwanted check"))


def receipt():
    project = {"head": "a", "made": ["a"], "check_evidence": {
        "check": {"status": "ok", "head": "a", "confirmed_summary": True}},
        "last_run": {"head": "a", "complete": True, "ok": True, "exit": 0}}
    return project, {"git_notice": True, "git_review_head": "a", "inspection_prompts": 2}


def test_recheck_only_identical_verified_files_and_host_proof():
    p, m = receipt()
    for msg in ("", "Workspace text", "Ancestry failed"):
        assert not rules.missing_delivery(p, m, lambda _: msg)
    assert "Uncommitted edits" in rules.missing_delivery(p, m, lambda head: rules.NO_LOCAL_COMMIT)
    for name, value in (("git_notice", False), ("inspection_prompts", 1), ("git_review_head", "old")):
        assert not rules.missing_delivery(p, {**m, name: value}, lambda _: pytest.fail("unsafe"))
    for name, value in (("head", "old"), ("status", "failed"), ("confirmed_summary", False)):
        changed = copy.deepcopy(p)
        changed["check_evidence"]["check"][name] = value
        assert not rules.missing_delivery(changed, m, lambda _: pytest.fail("unsafe"))
