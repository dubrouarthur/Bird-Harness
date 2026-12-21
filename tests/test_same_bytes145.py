"""Idempotent saves must not invalidate earlier tests or manufacture authorship."""

import json
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules
from birds.harness.guard import ToolError


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("unchanged.py").write_bytes("data = 'café'\r\n".encode())
    return cli.Project([], [])


@pytest.mark.parametrize("append", [False, True])
def test_noop_save_preserves_revision_and_tests(repo, append):
    before = repo.state["head"]
    path = Path("unchanged.py")
    previous = path.stat()
    args = {"command": "python3 -m pytest -q"}
    receipt = dict(**args, head=before, ok=True, exit=0, complete=True)
    repo.state["last_run"] = receipt
    rules.observe(repo.state, args, receipt, "2 passed in 0.03s", long_repository=True)
    assert rules.current_test(repo.state, before)
    repo.submit_ref = lambda _: "not-used"
    output = repo.execute(
        "project_write",
        {
            "path": str(path),
            "content": "" if append else path.read_bytes().decode(),
            "append": append,
        },
    )
    assert repo.state["head"] == repo.rpc("head", {})["head"] == before
    assert path.stat().st_ino == previous.st_ino
    assert path.stat().st_mtime_ns == previous.st_mtime_ns
    assert rules.current_test(repo.state, before)
    assert not repo.state["made"] and not repo.saved_blobs
    assert "unchanged" in output.lower()


def test_same_length_real_save_then_repeat_preserves_original_save_credit(repo):
    repo.submit_ref = lambda _: "not-used"
    before = repo.state["head"]
    req = {"path": "unchanged.py", "content": "data = 'capé'\r\n"}
    repo.execute("project_write", req)
    after = repo.state["head"]
    assert before != after and Path(req["path"]).read_bytes() == req["content"].encode()
    owned = repo.saved_blobs.copy()
    assert owned
    repo.execute("project_write", req)
    assert repo.saved_blobs == owned and repo.state["made"] == [after]


def test_noop_during_external_change_does_not_claim_it(repo):
    Path("other.txt").write_text("not made by agent")
    before = repo.state["head"]
    repo.execute(
        "project_write", {"path": "unchanged.py", "content": "data = 'café'\r\n"}
    )
    assert repo.state["head"] != before and repo.state["external_revision_seen"]
    assert not repo.state["made"]


def test_stale_expectation_cannot_be_masked_by_equal_bytes(repo):
    with pytest.raises(ToolError, match="file changed"):
        repo.rpc(
            "project_write",
            {
                "path": "unchanged.py",
                "content": "data = 'café'\r\n",
                "expected": "0" * 64,
            },
        )


def test_empty_new_file_and_real_append_are_changes(repo):
    name = "empty.py"
    repo.execute("project_write", {"path": name, "content": ""})
    repo.execute("project_write", {"path": name, "content": "x", "append": True})
    assert Path(name).read_bytes() == b"x" and len(repo.state["made"]) == 2


@pytest.mark.parametrize(
    "field,invalid",
    [("created", True), ("unchanged", 1), ("output", "Wrote unchanged.py (1 bytes)")],
)
def test_malformed_noop_receipt_remains_uncertain(repo, monkeypatch, field, invalid):
    run = cli.subprocess.run

    def intercept(*args, **kwargs):
        out = run(*args, **kwargs)
        if json.loads(kwargs["input"])[0] == "project_write":
            row = json.loads(out.stdout)
            out.stdout = json.dumps({**row, field: invalid})
        return out

    monkeypatch.setattr(cli.subprocess, "run", intercept)
    with pytest.raises(ToolError):
        repo.execute(
            "project_write", {"path": "unchanged.py", "content": "data = 'café'\r\n"}
        )
    assert repo.state["save_uncertain"] and not repo.state["made"]
