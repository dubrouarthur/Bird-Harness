"""Recognize complete local runner reports without granting replay or merging test identities."""
import json

import pytest

from birds.canvas import work_evidence as rules

PY = "PYTHONPATH=. python3 -m pytest -q"
NPM = "npm test"
QUIET = "..                        [100%]\n2 passed in 0.06s\n"
SPEC = """> @scope/local-example@1.2.3-beta.1 test
> node --test

✔ private case (1.567ms)
ℹ tests 1
ℹ suites 0
ℹ pass 1
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 72.427
"""
TAP = """> test
> node --test

TAP version 13
# Subtest: private case
ok 1 - private case
  ---
  duration_ms: 0.654
  type: 'test'
  ...
1..1
# tests 1
# suites 0
# pass 1
# fail 0
# cancelled 0
# skipped 0
# todo 0
# duration_ms 130.07
"""


def record(state, cmd, report, cwd="", **overrides):
    args = {"command": cmd, "directory": cwd}
    receipt = {**args, "head": state["head"], "exit": 0, "complete": True, "ok": True, **overrides}
    state["last_run"] = receipt
    rules.observe(state, args, receipt, report)
    return receipt


@pytest.mark.parametrize(("cmd", "report"), [
    (NPM, SPEC), (NPM, TAP), (NPM, TAP.replace("  type: 'test'\n", "")),
    (PY, QUIET), ("env PYTHONPATH=. pytest -q", QUIET), ("PYTHONPATH=. python -m pytest -q", QUIET),
    (PY, QUIET.replace("..", ".  [ 50%]\n.")),
])
def test_local_summary_is_current_only_and_never_licenses_a_replay(cmd, report):
    state = {"head": "h", "made": ["h"]}
    args = {"command": cmd}
    assert not rules.final_suite(state, args, "h")
    assert not rules.requested_repo_suite(state, args, "h")
    receipt = record(state, cmd, "exit 0\n" + report.replace("\n", "\r\n"))
    assert rules.current_test(state, "h") and not rules.replayable(receipt)
    assert not rules.retry(state, "next", subdirectories=True)
    ledger = json.dumps(state["check_evidence"])
    assert "private case" not in ledger and "local-example" not in ledger and "PYTHONPATH" not in ledger
    state["head"] = "next"
    assert not rules.current_test(state, "next")


@pytest.mark.parametrize(("cmd", "report"), [(PY, QUIET), (NPM, SPEC)])
@pytest.mark.parametrize("changes", [
    {"complete": False}, {"head": "old"}, {"exit": 1}, {"ok": 1}, {"exit": False}, {"cwd": "other"},
    {"directory": "different"}, {"timed_out": True}, {"unverified": True}, {"empty_suite": True},
    {"background": True}, {"changed_during_run": True}, {"suite_issue": "conflict"}, {"truncated": True},
    {"clipped": True}, {"omitted": True}, {"error": "lost"}, {"capture_incomplete": True},
])
def test_incomplete_or_different_scope(cmd, report, changes):
    state = {"head": "h", "made": ["h"]}
    record(state, cmd, report, **changes)
    assert not any(row.get("confirmed_summary") for row in state.get("check_evidence", {}).values())


@pytest.mark.parametrize(("cmd", "report"), [
    ("npm run test", SPEC), ("npm test -- silent", SPEC), ("npm test || true", SPEC), ("cd app && npm test", SPEC),
    ("env NODE_ENV=qa npm test", SPEC), ("npm test | tail", SPEC), ("npm test; echo done", TAP),
    ("PYTHONPATH=src python3 -m pytest -q", QUIET), ("PYTHONPATH=$PWD python3 -m pytest -q", QUIET),
    ("PYTHONPATH=. PATH=/tmp python3 -m pytest -q", QUIET), ("cd pkg && " + PY, QUIET),
    (PY + " -k foo", QUIET), (PY + " tests/test_foo.py", QUIET), (PY + " || true", QUIET),
    (PY + " --collect-only", QUIET), (PY, "2 passed in 0.06s"), (PY, QUIET.replace("..", ".")),
    (PY, QUIET.replace("100", "99")), (PY, "1 failed\n" + QUIET), (PY, QUIET + QUIET),
    (NPM, SPEC.replace("✔ private case (1.567ms)\n", "")), (NPM, SPEC.replace("suites 0", "suites 1")),
    (NPM, SPEC.replace("pass 1", "pass 2")), (NPM, SPEC.replace("fail 0", "fail 1")),
    (NPM, SPEC.replace("todo 0", "todo 1")), (NPM, SPEC.replace("node --test", "node --test || true")),
    (NPM, SPEC.replace("> node --test", "> echo node --test")), (NPM, SPEC + "extra"),
    (NPM, SPEC.replace("duration_ms", "other")), (NPM, SPEC.replace("private", "failed")),
    (NPM, TAP.replace("ok 1", "not ok 1")), (NPM, TAP.replace("ok 1", "ok 2")),
    (NPM, TAP.replace("ok 1 - private", "ok 1 - different")), (NPM, TAP.replace("1..1", "1..2")),
    (NPM, TAP.replace("tests 1", "tests 2").replace("pass 1", "pass 2").replace("1..1", "1..2")),
    (NPM, TAP.replace("  ...\n", "")), (NPM, TAP.replace("skipped 0", "skipped 1")),
    (NPM, TAP.replace("cancelled 0", "cancelled 1")), (NPM, TAP + TAP), (NPM, TAP[7:]),
    (NPM, "[... 2800 bytes omitted ...]\n" + TAP),
])
def test_only_literal_launchers_and_complete_consistent_reports(cmd, report):
    state = {"head": "h"}
    record(state, cmd, report)
    assert not rules.current_test(state, "h")


@pytest.mark.parametrize(("cmd", "report"), [(PY, QUIET), (NPM, SPEC)])
def test_different_launcher_and_directory_cannot_retire_a_failed_assertion(cmd, report):
    state = {"head": "h", "made": ["h"]}
    record(state, "python3 -m pytest -q", "1 failed in 0.15s", exit=1, ok=False)
    record(state, cmd, report, cwd="other", exit=1, ok=False)
    record(state, cmd, report)
    assert len(rules.pending(state, "h")) == 2 and not rules.current_test(state, "h")
    assert rules.current_failure(state, "h", {"command": "git add -- code.py"})
    assert not rules.delivery_stage(state, {"files": ["code.py"]}, "h", {"command": "git status"})


@pytest.mark.parametrize(("report", "status"), [
    (SPEC.replace("node --test", "node --test || true").replace("pass 1", "pass 0").replace("fail 0", "fail 1"),
     "conflict"),
    (TAP.replace("pass 1", "pass 0").replace("cancelled 0", "cancelled 1"), "conflict"),
    (TAP.replace("pass 1", "pass 0").replace("skipped 0", "skipped 1"), "skipped"),
])
def test_masked_node_failure_survives_a_successful_python_suite(report, status):
    state = {"head": "h", "made": ["h"]}
    receipt = record(state, NPM, report)
    assert receipt["suite_issue"] == status and receipt["exit"] == 0
    assert rules.command_issue(NPM, report) == status
    record(state, PY, QUIET)
    assert not rules.current_test(state, "h")
    assert [r["status"] for r in rules.pending(state, "h")] == [status]
    record(state, NPM, SPEC)
    assert rules.current_test(state, "h")
