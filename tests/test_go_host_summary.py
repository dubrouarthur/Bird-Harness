"""Go evidence is validated on the host. A focused hint or tool field cannot certify it."""
import json

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules
from birds.harness import guard

CMD = "go test -count=1 -v ./..."
GO = "=== RUN   TestFixture\n--- PASS: TestFixture (0.00s)\nPASS\nok  \tlocal.invalid/demo\t0.003s\n"


@pytest.fixture
def host(monkeypatch):
    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "tip"}
        assert kind == "project_run"
        return {"head": "tip", "exit": 0, "timed_out": False, "output": GO, **self.reply}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    agent = cli.Project(["env"], [])
    agent.submit_ref = lambda *_: None
    agent.reply = {}
    return agent


def run(host, cmd=CMD, *, directory="", long=True, **reply):
    args = {"command": cmd, "directory": directory}
    host.reply = reply
    shown = host.execute("project_run", args)
    last = host.state["last_run"]
    proof = host.take_go_summary(last, shown, CMD)
    assert not host.take_go_summary(last, shown, CMD) and host._go_summary is None
    rules.observe(host.state, args, last, shown, long_repository=long, host_go_summary=proof)
    return proof


def test_exact_direct_recheck_retires_only_display_uncertainty(host):
    for i in range(1, 35):
        assert not run(host, CMD + f" | tail -n {i}", output="ok\n", checked_tail=True)
    assert len(rules.pending(host.state, "tip")) == 34
    assert run(host)
    row, = host.state["check_evidence"].values()
    assert row["confirmed_summary"] and row["metadata_only"]
    assert rules.current_test(host.state, "tip")
    assert not rules.retry(host.state, "next", subdirectories=True)
    assert "TestFixture" not in json.dumps(host.state)
    assert "--- PASS: [REDACTED]" in host.records[-1]["result"]
    assert "PASS: TestFixture" not in repr(host.records)
    assert not rules.current_test({**host.state, "head": "next"}, "next")


def test_other_scopes_failures_and_stale_views_remain_open(host):
    tail = CMD + " | tail -1"
    host.state["head"] = "old"
    run(host, CMD + " | tail -2", checked_tail=True, head="old")
    host.state["head"] = "tip"
    run(host, tail, checked_tail=True, directory="other")
    run(host, "go test -v | tail -1", checked_tail=True)
    run(host, tail, checked_tail=True, exit=1, output="FAIL\n")
    assert run(host)
    pending = rules.pending(host.state, "tip")
    assert len(pending) == 4 and sum(r["status"] == "failed" for r in pending) == 1
    assert not rules.current_test(host.state, "tip")


@pytest.mark.parametrize("cmd", [
    "go test -v -run TestFixture", CMD + " | tail -1", CMD + " | head -1",
    CMD + " || true", "cd lib && " + CMD, "env FLAG=1 " + CMD, "go test ./...", "go test -v -list .",
])
def test_command_scope_is_not_extended(host, cmd):
    assert not run(host, cmd)
    assert not rules.current_test(host.state, "tip")


@pytest.mark.parametrize("report", [
    GO.replace("PASS: TestFixture", "PASS: TestHiddenValue"),
    GO.replace("PASS:", "SKIP:"), GO.replace("PASS:", "FAIL:"), GO.replace("0.003s", "(cached)"),
    GO + GO, "exit 0\n" + GO, GO + "other\n", GO + " " * 8192, guard.redact(GO), "", "PASS\n",
    "go_summary=true\n" + GO, "FAIL\n" + GO, GO + "?\tpkg [no test files]\n",
])
def test_malformed_or_ambiguous_raw_report_cannot_be_repaired_by_flags(host, report):
    assert not run(host, output=report, host_go_summary=True, go_summary=True, focused_go_observed=True)
    assert not rules.current_test(host.state, "tip")
    assert "TestHiddenValue" not in repr(host.state) + repr(host.records)


@pytest.mark.parametrize("field", [
    {"head": "changed"}, {"exit": 1}, {"exit": False}, {"timed_out": True}, {"unverified": True},
    {"capture_incomplete": True}, {"checked_tail": True}, {"background": True}, {"truncated": True},
    {"omitted": True}, {"clipped": True}, {"empty_suite": True}, {"suite_issue": "conflict"},
    {"changed_during_run": True},
])
def test_weak_worker_receipt_cannot_supply_a_proof(host, field):
    assert not run(host, **field)
    assert not rules.current_test(host.state, "tip")


@pytest.mark.parametrize("change", ["copy", "shown", "command", "directory", "head", "unverified"])
def test_changed_or_copied_observation_consumes_but_cannot_use_proof(host, change):
    shown = host.execute("project_run", {"command": CMD})
    receipt = host.state["last_run"]
    if change == "copy":
        receipt = dict(receipt)
    elif change == "shown":
        shown += "different"
    else:
        receipt[change] = "different"
    assert not host.take_go_summary(receipt, shown, CMD)
    assert host._go_summary is None


def test_no_proof_from_tool_fields_or_outside_long_session(host):
    assert run(host, long=False)
    assert not rules.current_test(host.state, "tip")
    last = host.state["last_run"]
    last.update(host_go_summary=True, go_summary=True, focused_go_observed=True)
    rules.observe(host.state, {"command": CMD}, last, guard.redact(GO), long_repository=True)
    assert not rules.current_test(host.state, "tip")
    host.submit_ref = None
    assert not run(host)


def test_real_loop_with_scripted_transport_keeps_git_obligation(host, monkeypatch):
    command = CMD + " | tail -1"
    actions = [command, CMD]
    name = cli._named_base("Fix demo on a new branch from main, run go test ./... and commit your changes.")

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "tip"}
        if kind == "git_receipt":
            return {"head": "tip", "status": "clean", "oid": "a" * 40, "ref": name,
                    "branch": "main", "branches": {name: "a" * 40}, "changed": False}
        assert kind == "project_run"
        tail = args["command"] == command
        return {"head": "tip", "exit": 0, "timed_out": False, "checked_tail": tail,
                "output": "ok\n" if tail else GO}

    calls = []

    def send(payload, timeout):
        calls.append(payload["messages"])
        assert len(calls) <= 8
        if not actions:
            return {"choices": [{"message": {"content": "No commit created."}, "finish_reason": "stop"}]}
        tool = {"id": f"p{len(calls)}", "type": "function",
                "function": {"name": "project_run", "arguments": {"command": actions.pop(0)}}}
        return {"choices": [{"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    result = cli.session("Fix demo on a new branch from main, run go test ./... and commit your changes.",
                         model="fixture", effort="high", prefix=["env"], transport=send, external_limits=True)
    assert not actions and result["calls"] == 2
    assert "revision unconfirmed" in result["outstanding"] and "Tests to verify" not in result["outstanding"]
    assert "PASS: [REDACTED]" in repr(calls) and "PASS: TestFixture" not in repr(calls)

@pytest.mark.parametrize("task,cmd,directory,accepted", [
    ("Run go test ./... and commit.", CMD, "", True),
    ("Run `go test -count=1 -v ./...`.", CMD, ".", True),
    ("Run go test -v ./....", CMD, "", True),
    ("Run go test.", "go test -v", "", True),
    ("Run the tests.", CMD, "", True),
    ("Run the tests.", "go test -v ./small", "", False),
    ("Run go test ./... and commit.", "go test -v ./small", "", False),
    ("Run go test ./... and commit.", "go test -v", "", False),
    ("Run go test ./small.", CMD, "", False),
    ("Run go test -race ./... and commit.", CMD, "", False),
    ("Run go test -run TestFixture and commit.", CMD, "", False),
    ("Run go test ./... and go test ./small.", CMD, "", False),
    ("Run go test ./... and commit.", CMD, "small", False),
    ("Run `cd small && go test ./...`.", CMD, "", False),
])
def test_requested_selection_cannot_be_substituted(host, task, cmd, directory, accepted):
    shown = host.execute("project_run", {"command": cmd, "directory": directory})
    assert host.take_go_summary(host.state["last_run"], shown, task) is accepted
