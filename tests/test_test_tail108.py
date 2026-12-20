"""A successful output viewer cannot hide a failing test or prove success."""
import os
from pathlib import Path
import stat

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules

pytestmark = pytest.mark.skipif(not os.access("/bin/bash", os.X_OK), reason="no bash")


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    tools = tmp_path / "bin"
    tools.mkdir()
    (tmp_path / "pkg").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", str(tools) + os.pathsep + os.environ["PATH"])
    for tool in ("go", "pytest", "node", "cargo"):
        entry = tools / tool
        entry.write_text(
            "#!/bin/sh\nprintf . >> \"$HOME/runs\"\n"
            "printf 'first diagnostic\\nlast line\\n'\n"
            "case \"$*\" in *pass*) exit 0;; *) exit 7;; esac\n"
        )
        entry.chmod(stat.S_IRWXU)
    home = tmp_path.parent / (tmp_path.name + "_logs")
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    return cli.Project([], []), home / "runs"


def execute(agent, cmd):
    args = {"command": cmd}
    out = agent.execute("project_run", args)
    last = agent.state["last_run"]
    rules.observe(agent.state, args, last, out, long_repository=True)
    return last, out


@pytest.mark.parametrize("cmd", [
    "go test ./... 2>&1 | tail -1",
    "go test -run '^(TestOne|TestTwo)$' ./pkg | tail -n 1",
    "cd pkg && go test ./... 2>&1|tail -1",
    "pytest -q tests/test_alpha.py|tail -1",
    "node --test tests/unit.js 2>&1 | tail -1",
    "cargo test --lib | tail -n1",
])
def test_failure_cannot_be_hidden_by_tail(sandbox, cmd):
    agent, runs = sandbox
    last, out = execute(agent, cmd)
    assert runs.read_text() == "."
    assert last["checked_tail"] and last["exit"] == 7 and not last["ok"]
    assert last["command"] == cmd and "first diagnostic" not in out
    assert "Pipeline failed" in out and "last line" in out
    row, = agent.state["check_evidence"].values()
    assert row["status"] == "failed"
    assert not row.get("assertion_failed") and not row.get("confirmed_summary")
    assert not rules.replayable(last)


def test_positive_tail_never_grants_a_pass(sandbox):
    agent, runs = sandbox
    last, out = execute(agent, "go test ./pass | tail -1")
    assert last["exit"] == 0 and last["checked_tail"] and "does not verify" in out
    assert runs.read_text() == "."
    row, = agent.state["check_evidence"].values()
    assert row["status"] == "unknown"
    assert not rules.current_test(agent.state, agent.state["head"])
    assert not rules.replayable(last)


@pytest.mark.parametrize("cmd", [
    "go test ./... | head -1",
    "go test | tail -1 | cat",
    "go test | grep last",
    "go test | tail -1 || true",
    "go test | tail -1; true",
    "go test | tail -1 && true",
    "go test | tail -1 > snippet",
    "go test | tail -1 # comment",
    "go test | tail -1\ntrue",
    "go test | tail -1 /dev/null",
    "go test | tail -n +2",
    "go test | tail -1 & wait",
    "go test $OPTIONS | tail -1",
    "echo 'go test | tail -1'",
    "false | tail -1",
])
def test_unrelated_shell_semantics_unchanged(sandbox, cmd):
    agent, _ = sandbox
    last, out = execute(agent, cmd)
    assert not last.get("checked_tail") and "pipefail" not in out
    assert last["exit"] == 0


def test_a_filter_failure_is_not_an_assertion_failure(sandbox):
    agent, _ = sandbox
    tail = Path("bin/tail")
    with open(tail, "w") as f:
        f.write("#!/bin/sh\ncat >/dev/null\nexit 9\n")
    os.chmod(tail, stat.S_IRWXU)
    agent.state["head"] = agent.rpc("head", {})["head"]
    last, _ = execute(agent, "go test ./pass | tail -1")
    assert last["exit"] == 9
    row, = agent.state["check_evidence"].values()
    assert row["status"] == "failed" and not row.get("assertion_failed")
