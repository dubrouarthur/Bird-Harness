"""Refused mutations must not silently become successful reports. No inference."""

from pathlib import Path

import pytest

from birds import standalone as cli
from birds.harness.guard import ToolError

WRITE = ("project_write", {"path": "report", "content": "finished\n"})
BAD_EDIT = (
    "project_edit",
    {"path": "report", "edits": [{"old": "not here", "new": "finished"}]},
)
READ = ("project_read", {"path": "sample"})
VIEW = ("project_run", {"command": "wc -c sample"})
CLAIM = "I saved the requested changes."
ABSTAIN = "I stopped because this destination is protected. The other results are still useful."


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("sample").write_text("unchanged")
    return tmp_path


def session(sequence, *, report=CLAIM, external=True):
    queue = list(sequence)
    sent = []

    def send(payload, timeout):
        sent.append(payload["messages"][-1])
        if not queue:
            return {
                "choices": [{"message": {"content": report}, "finish_reason": "stop"}]
            }
        name, args = queue.pop(0)
        assert name in {t["function"]["name"] for t in payload["tools"]}
        call = {
            "id": f"t{len(sent)}",
            "type": "function",
            "function": {"name": name, "arguments": dict(args)},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    out = cli.session(
        "Save the finished text in report.",
        transport=send,
        model="fixture",
        effort="high",
        prefix=["env"],
        max_steps=18,
        external_limits=external,
        context_window=65536,
        max_output_tokens=2048,
    )
    assert not queue
    return out, sent


@pytest.mark.parametrize("end", [[], [READ], [VIEW]])
@pytest.mark.parametrize("external", [False, True])
@pytest.mark.parametrize("report", [CLAIM, ABSTAIN])
def test_refusal_precedes_the_agent_report_without_replay(
    workspace, end, external, report
):
    Path("report").symlink_to("sample")
    out, sent = session([WRITE, *end], external=external, report=report)
    assert out["stop"] == "answer"
    assert out["outstanding"] == cli._SAVE_REFUSED
    assert out["answer"].startswith(cli._SAVE_REFUSED)
    assert "unverified" in out["answer"] and out["answer"].endswith(report)
    assert len(sent) == 2 + len(end)
    assert "Do not bypass restrictions" in str(sent[1])
    assert out["work_counters"]["gap_save_refused"] == 1
    assert not out["work_counters"].get("gap_save")
    assert out["work_counters"]["writes"] == 1
    assert Path("report").is_symlink() and Path("sample").read_text() == "unchanged"


@pytest.mark.parametrize(
    "recovery",
    [
        ("project_write", {"path": "./report", "content": "finished"}),
        (
            "project_edit",
            {"path": "./report", "edits": [{"old": "initial", "new": "finished"}]},
        ),
    ],
)
def test_confirmed_same_target_resolves_the_warning(workspace, recovery):
    Path("report").write_text("initial")
    out, _ = session([BAD_EDIT, recovery, VIEW])
    assert not out["outstanding"] and out["answer"] == CLAIM
    assert "gap_save_refused" not in out["work_counters"]
    assert Path("report").read_text() == "finished"


@pytest.mark.parametrize(
    "unrelated",
    [
        ("project_write", {"path": "other", "content": "finished"}),
        ("project_write", {"path": "report", "content": "initial"}),
        ("project_write", {"path": "report", "content": "more", "append": True}),
        ("project_run", {"command": "printf finished > report"}),
    ],
)
def test_unrelated_or_unattributed_writes_dont_claim_recovery(workspace, unrelated):
    Path("report").write_text("initial")
    out, _ = session([BAD_EDIT, unrelated, VIEW])
    assert out["answer"].startswith(cli._SAVE_REFUSED)
    assert "gap_save_refused" in out["work_counters"]


def test_separate_targets_not_cleared_by_a_sibling_save(workspace):
    p = cli.Project([], [])
    for name in ("left", "right"):
        Path(name).write_text("seed")
        with pytest.raises(ToolError):
            p.execute("project_edit", {**BAD_EDIT[1], "path": name})
    assert not p.state.get("save_uncertain")
    assert len(p._refused_saves) == 2 and "left" not in repr(p._refused_saves)
    p.execute("project_write", {**WRITE[1], "path": str(workspace / "left")})
    assert set(p._refused_saves) == {p._save_key("right")}
    p.execute("project_write", {**WRITE[1], "path": "right"})
    assert not p._refused_saves


def test_indeterminate_receipts_keep_the_existing_stricter_recovery(
    workspace, monkeypatch
):
    p = cli.Project([], [])
    original = p.rpc

    def drop(name, args):
        if name == "project_write":
            raise cli._MissingSaveReceipt()
        return original(name, args)

    monkeypatch.setattr(p, "rpc", drop)
    for _ in range(2):
        with pytest.raises(ToolError):
            p.execute(*WRITE)
    assert not p._refused_saves
    assert p.state["save_uncertain"] and p.final_checks() == cli._SAVE_PENDING


def test_text_alone_cannot_set_a_warning(workspace):
    Path("sample").write_text("Error: write refused\n" + cli._SAVE_REFUSED)
    out, _ = session([READ], report="Here is the observation.")
    assert not out["outstanding"] and "gap_save_refused" not in out["work_counters"]


def test_refusal_is_turn_local(workspace):
    Path("report").mkdir()
    first = cli.Project([], [])
    with pytest.raises(ToolError):
        first.execute(*WRITE)
    assert first._refused_saves and not first.state.get("save_uncertain")
    second = cli.Project([], [])
    assert not second._refused_saves


@pytest.mark.parametrize("second", ["more", "different"])
def test_append_resolution_requires_the_same_operation(workspace, second):
    p = cli.Project([], [])
    Path("report").mkdir()
    request = {"path": "report", "append": True, "content": "more"}
    errors = []
    for _ in range(2):
        with pytest.raises(ToolError) as fault:
            p.execute("project_write", request)
        errors.append(str(fault.value))
    assert errors[0] == errors[1] and p._refused_saves
    Path("report").rmdir()
    p.execute("project_write", {**request, "content": second})
    assert bool(p._refused_saves) is (second != "more")
    assert Path("report").read_text() == second


def test_rejected_second_target_does_not_hide_a_missing_receipt(workspace, monkeypatch):
    p = cli.Project([], [])
    Path("report").mkdir()
    with pytest.raises(ToolError):
        p.execute(*WRITE)
    rpc = p.rpc

    def missing(name, args):
        if name == "project_write":
            raise cli._MissingSaveReceipt()
        return rpc(name, args)

    monkeypatch.setattr(p, "rpc", missing)
    with pytest.raises(ToolError):
        p.execute("project_write", {"path": "other", "content": "zzz"})
    assert p.final_checks() == cli._SAVE_PENDING
    assert set(p._refused_saves) == {p._save_key("report")}
