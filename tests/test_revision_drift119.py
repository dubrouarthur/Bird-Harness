"""Revisions moving under checks. Exercise Git and commands with no provider."""
import copy
import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules


def observation(index, *, ok=True, **extra):
    before, after = f"start-{index}", f"end-{index}"
    args = {"command": f"pytest -q private_{index}.py | tail -1"}
    receipt = {**args, "head": before, "changed_during_run": True, "complete": True,
               "exit": 0 if ok else 1, "ok": ok, **extra}
    project = {"head": after, "made": [after], "last_run": receipt}
    rules.observe(project, args, receipt, "exit 0\n", long_repository=True)
    return project, before, args


def record(drift, n, **kwargs):
    project, before, args = observation(n, **kwargs)
    drift.observe(project, before, args, n)
    return project


def test_separate_interleaved_revisions_without_grant_or_replay():
    drift = rules.RevisionDrift()
    mem = {"wrote_at": 2, "finish_review": 1, "idle": 3, "gates": 1}
    calls = []

    def pending(head):
        calls.append(head)
        return True

    for n in (3, 5, 8, 10, 11, 12, 14, 17, 18, 19, 20, 21, 22):
        project = record(drift, n, ok=n != 8)
        prior = copy.deepcopy(project)
        note = drift.review(project, mem, n, pending)
        assert bool(note) == (n in (8, 17))
        if note:
            assert "git status --short" in note and "private_" not in note
            assert "directly" in note and "unverified" in note
        assert not drift.review(project, mem, n, pending)
        assert project == prior and not rules.current_test(project, project["head"])
        assert rules.retry(project, project["head"], subdirectories=True) is None
    assert calls == ["end-8", "end-17"]
    assert drift.events == 13 and drift.probes == 2
    assert mem == {"wrote_at": 2, "finish_review": 1, "idle": 3, "gates": 1, "revision_reviews": 2}


@pytest.mark.parametrize("flags", [
    {"complete": False}, {"timed_out": True}, {"unverified": True}, {"background": True},
    {"changed_during_run": False}, {"exit": True}, {"capture_incomplete": True},
    {"head": "old"}, {"directory": "wrong"}, {"command": "unrelated"}, {"exit": 2},
])
def test_ambiguous_receipts_do_not_trigger(flags):
    drift = rules.RevisionDrift()
    record(drift, 1)
    record(drift, 2, **flags)
    project = record(drift, 3)
    assert not drift.review(project, {}, 3, lambda _: pytest.fail("unwanted Git call"))


@pytest.mark.parametrize("mem", [{"wrote_at": 2}, {"steer_seen": True}, {"steer_pending": True},
                                 {"asset_recovery": True}, {"partial": True}, {"delivered_at_limit": True},
                                 {"resuming_empty": True}, {"read_retry_only": True}])
def test_exclude_edit_boundaries_and_pending_interventions(mem):
    drift = rules.RevisionDrift()
    for i in range(1, 4):
        project = record(drift, i)
    assert not drift.review(project, mem, 3, lambda _: pytest.fail("unwanted Git call"))


@pytest.mark.parametrize("status", [False, 1, None, "after_commit", {}, "unknown"])
def test_require_dirty_branch_confirmed_by_host(status):
    drift = rules.RevisionDrift()
    for i in range(1, 4):
        project = record(drift, i)
    assert not drift.review(project, {}, 3, lambda _: status)
    record(drift, 3)  # No double counting a receipt on the same turn.
    assert drift.events == 3 and drift.probes == 1


def test_old_observations_expire():
    drift = rules.RevisionDrift()
    for n in (1, 2, 30):
        project = record(drift, n)
    assert not drift.review(project, {}, 30, lambda _: pytest.fail("too old"))


def test_real_filtered_tests_that_write_reports_do_not_establish_a_pass(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))

    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("n=1\n")
    for n in range(3):
        Path(f"test_{n}.py").write_text(
            "import unittest, calc\nfrom pathlib import Path\n"
            "class T(unittest.TestCase):\n"
            "    def test_value(self):\n"
            "        with Path('report.txt').open('a') as report:\n"
            f"            report.write('{n}')\n"
            "        self.assertEqual(calc.n, 2)\n"
        )
    git("add", "calc.py", "test_0.py", "test_1.py", "test_2.py")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    script = [
        ("project_run", {"command": "git switch -c revision"}),
        ("project_edit", {"path": "calc.py", "edits": [{"old": "n=1", "new": "n=2"}]}),
    ]
    script.extend(("project_run", {"command": f"python3 -m unittest -q test_{n}.py 2>&1 | tail -1"})
                  for n in range(3))
    reviews = []
    turns = []

    def send(payload, timeout):
        turns.append(1)
        assert len(turns) <= 14
        if not script:
            if any(m["role"] == "user" and "Workspace drift" in m["content"] for m in payload["messages"]):
                reviews.append(len(turns))
            return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}
        name, args = script.pop(0)
        call = {"id": "p" + str(len(turns)), "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    report = cli.session("Fix calc on a new branch from main and commit your changes.",
                         model="fixture", effort="high", prefix=["env"], transport=send, external_limits=True)
    assert not script and report["outstanding"]
    assert git("rev-parse", "HEAD") == git("rev-parse", "main") == base
    assert not git("diff", "--cached") and Path("report.txt").read_text() == "012"
    counters = report["work_counters"]
    assert counters["stale_checks"] == counters["open_checks"] == 3
    assert counters["revision_events"] == 3 and counters["revision_probes"] == 1
    assert reviews and reviews[0] == 6 and counters["revision_reviews"] == 1
