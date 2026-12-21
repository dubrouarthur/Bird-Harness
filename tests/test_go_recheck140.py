"""Only a bound, complete Go proof can resolve an equivalent filtered view."""

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules

DIRECT = "go test -count=1 -v ./..."
DISPLAY = "go test ./... | tail -1"
GO = "=== RUN   TestFixture\n--- PASS: TestFixture (0.00s)\nPASS\nok  \tlocal.invalid/demo\t0.003s\n"


@pytest.fixture
def host(monkeypatch):
    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "tip"}
        assert kind == "project_run"
        return {
            "head": self.state["head"],
            "exit": 0,
            "timed_out": False,
            "output": GO,
            **self.reply,
        }

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    agent = cli.Project(["env"], [])
    agent.submit_ref = lambda *_: None
    return agent


def run(
    host,
    cmd,
    *,
    task="Run go test ./... and commit.",
    directory="",
    binding="live",
    **reply,
):
    args = {"command": cmd, "directory": directory}
    host.reply = reply
    shown = host.execute("project_run", args)
    last = host.state["last_run"]
    proof = host.take_go_summary(last, shown, task)
    assert not host.take_go_summary(last, shown, task)
    receipt = dict(last) if binding == "copy" else last
    rules.observe(
        host.state,
        args,
        receipt,
        shown,
        long_repository=binding != "short",
        host_go_summary=proof and binding != "missing",
    )
    return proof


def view(host, cmd=DISPLAY, **kw):
    assert not run(host, cmd, checked_tail="tail" in cmd, output="ok\n", **kw)
    assert not rules.current_test(host.state, "tip")


@pytest.mark.parametrize(
    "old", ["", " -v", " -count=1", " -v -count=1", " -count=1 -v"]
)
@pytest.mark.parametrize("new", [" -v -count=1", " -count=1 -v"])
@pytest.mark.parametrize("pipe", [" | tail -1", " 2>&1 | head -n 40"])
def test_visible_flags_do_not_change_packages(host, old, new, pipe):
    view(host, "go test" + old + " ./..." + pipe)
    assert len(rules.pending(host.state, "tip")) == 1
    assert run(host, "go test" + new + " ./...")
    (row,) = host.state["check_evidence"].values()
    assert row["confirmed_summary"] and "go_display_of" not in row
    assert rules.current_test(host.state, "tip")
    assert not rules.retry(host.state, "next", subdirectories=True)
    assert "TestFixture" not in repr(host.state)
    assert "PASS: TestFixture" not in repr(host.records)


@pytest.mark.parametrize("packages", ["", " ./alpha", " ./alpha ./beta", " ./..."])
def test_verbose_uncached_proof_and_literal_package_selection(host, packages):
    view(host, "go test" + packages + " | tail -n 4")
    assert run(
        host, "go test -v" + packages, task="Run go test" + packages + " and commit."
    )
    assert rules.current_test(host.state, "tip")


def test_metadata_only_views_never_gain_replay_rights(host):
    for i in range(1, 35):
        view(host, f"go test ./... | tail -n {i}")
    assert len(rules.pending(host.state, "tip")) == 34
    assert run(host, DIRECT)
    (row,) = host.state["check_evidence"].values()
    assert row["confirmed_summary"] and row["metadata_only"]
    assert rules.current_test(host.state, "tip")
    assert not rules.retry(host.state, "next", subdirectories=True)


@pytest.mark.parametrize(
    "old",
    [
        "go test -race ./...",
        "go test -run TestFixture ./...",
        "go test -skip TestOther ./...",
        "go test -count=2 ./...",
        "go test -count=1 -count=1 ./...",
        "go test -v -v ./...",
        "go test -short ./...",
        "go test -foo ./...",
        "go test ./alpha",
        "go test .",
        "go test",
        "go test ./... ./other",
        "go test ./... -v",
        "go test ./../...",
    ],
)
def test_other_display_obligations_stay_open(host, old):
    view(host, old + " | tail -1")
    assert run(host, DIRECT)
    assert len(rules.pending(host.state, "tip")) == 1
    assert not rules.current_test(host.state, "tip")


@pytest.mark.parametrize(
    "old,new",
    [
        ("go test -count=1 ./...", "go test -v ./..."),
        ("go test ./alpha ./beta", "go test -v ./beta ./alpha"),
        ("go test ./...", "go test -v ./alpha"),
        ("go test ./...", "go test -race -v ./..."),
        ("go test ./...", "go test -v -count=1 -count=1 ./..."),
        ("go test ./../demo", "go test -v ./../demo"),
        ("go test ./a//b", "go test -v ./a//b"),
    ],
)
def test_no_weaker_or_changed_recheck(host, old, new):
    view(host, old + " | tail -1")
    run(host, new, task=f"Run {new} and commit.")
    assert rules.pending(host.state, "tip")
    assert not rules.current_test(host.state, "tip")


def test_live_recheck_does_not_clear_stale_failed_or_other_directory(host):
    host.state["head"] = "old"
    view(host, "go test ./... | tail -2")
    host.state["head"] = "tip"
    view(host, "go test ./... | tail -3", directory="other")
    view(host, "go test ./... | tail -4", exit=1)
    view(host)
    assert len(rules.pending(host.state, "tip")) == 4
    assert run(host, DIRECT)
    pending = rules.pending(host.state, "tip")
    assert len(pending) == 3 and sum(r["status"] == "failed" for r in pending) == 1
    assert not rules.current_test(host.state, "tip")


@pytest.mark.parametrize("binding", ["missing", "copy", "short"])
def test_host_binding_is_required(host, binding):
    view(host)
    assert run(host, DIRECT, binding=binding)
    assert rules.pending(host.state, "tip")
    assert not rules.current_test(host.state, "tip")


@pytest.mark.parametrize(
    "bad",
    [
        {"output": GO.replace("0.003s", "(cached)")},
        {"output": GO.replace("PASS:", "SKIP:")},
        {"output": GO + "FAIL\n"},
        {"output": "PASS\n", "host_go_summary": True},
        {"output": GO + " " * 8192},
        {"exit": 1},
        {"timed_out": True},
        {"checked_tail": True},
        {"capture_incomplete": True},
        {"changed_during_run": True},
    ],
)
def test_invalid_proof_cannot_clear_a_view(host, bad):
    view(host)
    run(host, DIRECT, **bad)
    assert rules.pending(host.state, "tip")
    assert not rules.current_test(host.state, "tip")
