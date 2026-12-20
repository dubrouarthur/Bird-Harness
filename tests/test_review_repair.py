"""Use the standalone Loop with synthetic provider responses and RPC receipts only."""
from unittest.mock import patch

import pytest

from birds import standalone
from birds.canvas import work_evidence as rules

REVIEW = ["git status --short", "git diff --stat", "git add -- quote.py"]
COMMIT = "git commit -m repair -- quote.py"
TEST = "pytest -q"


def cycle(previous, new, *, rewrite=False, review=REVIEW):
    edit = ("project_write", {"path": "quote.py", "content": new}) if rewrite else (
        "project_edit", {"path": "quote.py", "edits": [{"old": previous, "new": new}]})
    return [edit, *(f"echo inspect-{new}-{i}" for i in range(7)), TEST, *review]


def simulate(plan, *, failing=None, external=True):
    revision = committed = "r0"
    sent = 0
    actions = []

    def rpc(self, name, args):
        nonlocal revision, committed
        if name == "head":
            return {"head": revision}
        if name == "git_receipt":
            return {"head": revision, "status": "clean" if revision == committed else "dirty",
                    "oid": ("1" if committed == "r0" else "2") * 40,
                    "branch": "main", "changed": committed != "r0"}
        if name == "project_read":
            return {"head": revision, "output": revision}
        if name == "project_write":
            revision = args["content"]
            return {"head": revision, "output": "Saved."}
        assert name == "project_run"
        cmd = args["command"]
        if cmd.startswith("git "):
            assert 0 < sent <= len(plan) and plan[sent - 1] == cmd
            actions.append((revision, cmd))
            if cmd == COMMIT:
                committed = revision
        failed = cmd == TEST and revision == failing
        return {"head": revision, "exit": int(failed), "timed_out": False,
                "output": ("1 failed" if failed else "1 passed") if cmd == TEST else "ok"}

    def send(payload, timeout):
        nonlocal sent
        sent += 1
        assert sent <= len(plan) + 10
        if sent > len(plan):
            return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}
        entry = plan[sent - 1]
        name, args = ("project_run", {"command": entry}) if isinstance(entry, str) else entry
        call = {"id": f"tool{sent}", "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    with patch.object(standalone.Project, "rpc", rpc):
        standalone.session("Fix it and commit your changes.", transport=send, model="fixture",
                           effort="high", prefix=[], max_steps=64, external_limits=external)
    assert sent >= len(plan), "the scripted proposal must actually be reached"
    return actions


def test_second_review_after_verified_edit():
    plan = cycle("r0", "r1") + cycle("r1", "r2") + [COMMIT]
    assert simulate(plan) == [(rev, cmd) for rev in ("r1", "r2") for cmd in REVIEW] + [("r2", COMMIT)]


def test_third_cycle_and_repeat_refused():
    plan = (cycle("r0", "r1") + cycle("r1", "r2", review=[*REVIEW, "git status -s"])
            + cycle("r2", "r3", review=["git diff --stat"]))
    assert simulate(plan) == [(rev, cmd) for rev in ("r1", "r2") for cmd in REVIEW]


def test_one_commit_only_even_after_second_edit():
    plan = cycle("r0", "r1") + [COMMIT] + cycle("r1", "r2", review=["git diff --stat", COMMIT])
    assert simulate(plan) == [("r1", cmd) for cmd in [*REVIEW, COMMIT]]


@pytest.mark.parametrize("reason", ["failed", "rewrite", "ordinary"])
def test_no_second_credit(reason):
    plan = cycle("r0", "r1", review=["git status"]) + cycle(
        "r1", "r2", rewrite=reason == "rewrite", review=["git diff --stat"])
    actions = simulate(plan, failing="r2" if reason == "failed" else None, external=reason != "ordinary")
    assert ("r2", "git diff --stat") not in actions


@pytest.mark.parametrize("problem", ["no_edit", "different_edit", "stale", "partial", "failed",
                                     "already_spent", "steered", "delivered", "unrelated", "background"])
def test_guard_requirements(problem):
    done = {"head": "A", "status": True, "repair_head": "B"}
    mem = {"files": {"quote.py": "edit"}, "reviewed_at_limit": done}
    suite = {"head": "B", "status": "ok", "confirmed_summary": True}
    last = {"head": "B", "ok": True, "exit": 0, "complete": True}
    project = {"head": "B", "made": ["A", "B"], "check_evidence": {"pytest": suite}, "last_run": last}
    args = {"command": "git add -- quote.py"}
    assert rules.delivery_stage(project, mem, "B", args) == "stage"
    assert done["head"] == "A"  # proposing a command is side-effect free
    if problem == "no_edit":
        del done["repair_head"]
    elif problem == "different_edit":
        done["repair_head"] = "C"
    elif problem == "stale":
        suite["head"] = "A"
    elif problem == "partial":
        last["complete"] = False
    elif problem == "failed":
        suite["status"] = "failed"
    elif problem == "already_spent":
        done["second"] = True
    elif problem == "steered":
        mem["steer_pending"] = ["pending"]
    elif problem == "delivered":
        mem["delivered_at_limit"] = True
    elif problem == "unrelated":
        args["command"] = "git add -- other.py"
    elif problem == "background":
        args["background"] = True
    assert not rules.delivery_stage(project, mem, "B", args)
