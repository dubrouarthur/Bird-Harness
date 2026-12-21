"""Simulate broken transport before and after the real atomic worker save."""

import json
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.harness.guard import ToolError

APPEND = {"path": "target", "content": "écho\r\n", "append": True}
EDIT = {"path": "target", "edits": [{"old": "seed", "new": "seedseed"}]}
WRITE = {"path": "target", "content": "replacement"}
READ = {"path": "target"}


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("target").write_bytes(b"seed\n")
    return cli.Project([], [])


def intercept(monkeypatch, mode, *, offline=False):
    dispatch = subprocess.run
    writes = []

    def damaged(cmd, **kwargs):
        name, args = json.loads(kwargs["input"])
        if name == "head" and offline and writes:
            raise OSError("no worker")
        if name != "project_write":
            return dispatch(cmd, **kwargs)
        writes.append(args["path"])
        if mode == "before":
            raise FileNotFoundError("missing worker")
        result = dispatch(cmd, **kwargs)
        if len(writes) > 1:
            return result
        data = json.loads(result.stdout)
        if mode == "timeout":
            raise subprocess.TimeoutExpired(cmd, 3)
        if mode == "exit":
            result.returncode = 1
        elif mode == "shape":
            result.stdout = "[]"
        elif mode == "truncated":
            result.stdout = result.stdout[:-5]
        elif mode == "stale":
            result.stdout = json.dumps({**data, "_receipt": "stale"})
        elif mode == "wrong":
            result.stdout = json.dumps({**data, "output": "Wrote different (3 bytes)"})
        elif mode == "missing":
            result.stdout = json.dumps({"head": data["head"]})
        elif mode == "conflict":
            result.stdout = json.dumps({**data, "error": "misleading success"})
        else:
            result.stdout = ""
        return result

    monkeypatch.setattr(cli.subprocess, "run", damaged)
    return writes


@pytest.mark.parametrize(
    "damage",
    [
        "empty",
        "shape",
        "missing",
        "truncated",
        "wrong",
        "conflict",
        "timeout",
        "exit",
        "stale",
    ],
)
@pytest.mark.parametrize(
    "name,args,expected",
    [
        ("project_write", APPEND, b"seed\n" + APPEND["content"].encode()),
        ("project_write", WRITE, b"replacement"),
        ("project_edit", EDIT, b"seedseed\n"),
    ],
)
def test_no_repeat_on_lost_receipt(project, monkeypatch, damage, name, args, expected):
    writes = intercept(monkeypatch, damage)
    target = Path("target")
    project.execute("project_read", READ)
    project.saved_blobs.update({"./target": "old", "other": "ok"})
    first = project.state["head"]
    with pytest.raises(ToolError, match="Save unconfirmed"):
        project.execute(name, args)
    assert (
        project.state["head"] != first
        and project.state["head"] == project.rpc("head", {})["head"]
    )
    assert project.state["save_uncertain"] and project.state["external_revision_seen"]
    assert project.saved_blobs == {"other": "ok"} and not project.state["made"]
    with pytest.raises(ToolError):
        project.execute(name, {**args, "path": "./target"})
    with pytest.raises(ToolError, match="Save unconfirmed"):
        project.execute(
            "project_write", {"path": str(target.resolve()), "content": "oops"}
        )
    assert writes == ["target"] and target.read_bytes() == expected
    assert "Requested content present" in project.execute("project_read", READ)
    assert not project.state.get("save_uncertain") and not project.state["made"]
    assert project.saved_blobs == {"other": "ok"}
    with pytest.raises(ToolError):
        project.execute(name, {**args, "path": str(target.resolve())})
    assert writes == ["target"] and target.read_bytes() == expected
    project.execute("project_write", {"path": "./target", "content": "different"})
    assert target.read_bytes() == b"different" and len(project.state["made"]) == 1


def test_worker_missing_before_dispatch_not_a_pending_write(project, monkeypatch):
    with monkeypatch.context() as m:
        intercept(m, "before")
        with pytest.raises(ToolError, match="did not start"):
            project.execute("project_write", APPEND)
    assert not project.state.get("save_uncertain")
    project.execute("project_write", APPEND)
    assert Path("target").read_bytes() == b"seed\n" + APPEND["content"].encode()


def test_refused_save_is_not_a_lost_receipt(project):
    Path("link").symlink_to("target")
    with pytest.raises(ToolError, match="regular file"):
        project.execute("project_write", {**APPEND, "path": "link"})
    assert not project.state.get("save_uncertain")
    assert Path("target").read_bytes() == b"seed\n"


def test_failed_revision_probe_does_not_authorize_replay(project, monkeypatch):
    with monkeypatch.context() as m:
        intercept(m, "empty", offline=True)
        with pytest.raises(ToolError):
            project.execute("project_write", APPEND)
    assert not project.state["head"] and project.state["save_uncertain"]
    with pytest.raises(ToolError):
        project.execute("project_write", APPEND)
    project.execute("project_read", READ)
    assert not project.state.get("save_uncertain") and not project.state["made"]


def test_recovery_is_per_target_and_does_not_assume_authorship(project, monkeypatch):
    intercept(monkeypatch, "shape")
    with pytest.raises(ToolError):
        project.execute("project_write", APPEND)
    project.execute("project_write", {**WRITE, "path": "other/target"})
    project.execute("project_read", {"path": "other/target"})
    assert project.state.get("save_uncertain") and len(project.state["made"]) == 1
    Path("target").write_bytes(b"external\n")
    result = project.execute("project_read", READ)
    assert "Requested content present" not in result and project.state.get(
        "save_uncertain"
    )
    assert len(project.state["made"]) == 1
    with pytest.raises(ToolError):
        project.execute("project_write", APPEND)
    project.execute("project_write", WRITE)
    assert not project.state.get("save_uncertain") and len(project.state["made"]) == 2


def test_unconfirmed_final_answer_is_held(project, monkeypatch):
    writes = intercept(monkeypatch, "empty")
    calls = []

    def send(payload, timeout):
        calls.append(payload)
        if len(calls) == 1:
            fn = {"name": "project_write", "arguments": json.dumps(APPEND)}
            return {
                "choices": [
                    {
                        "message": {"tool_calls": [{"function": fn}]},
                        "finish_reason": "tool_calls",
                    }
                ]
            }
        return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}

    result = cli.session(
        "Append to target", transport=send, model="fixture", effort="high", prefix=[]
    )
    assert writes == ["target"]
    assert (
        result["answer"] == result["outstanding"]
        and "Save unconfirmed" in result["answer"]
    )
    assert str(Path.cwd()) not in json.dumps(calls)


def test_read_past_eof_cannot_release_an_uncertain_save(project, monkeypatch):
    writes = intercept(monkeypatch, "stale")
    with pytest.raises(ToolError, match="Save unconfirmed"):
        project.execute("project_write", APPEND)
    project.execute("project_read", {**READ, "start": 9000})
    assert "Save unconfirmed" in project.final_checks()
    with pytest.raises(ToolError, match="Save unconfirmed"):
        project.execute("project_write", WRITE)
    assert writes == ["target"]


def test_recovery_write_must_still_match_the_observed_bytes(project, monkeypatch):
    intercept(monkeypatch, "shape")
    with pytest.raises(ToolError):
        project.execute("project_write", APPEND)
    Path("target").write_bytes(b"external\n")
    project.execute("project_read", READ)
    Path("target").write_bytes(b"external again\n")
    with pytest.raises(ToolError, match="file changed"):
        project.execute("project_write", WRITE)
    assert (
        project.state.get("save_uncertain")
        and Path("target").read_bytes() == b"external again\n"
    )
