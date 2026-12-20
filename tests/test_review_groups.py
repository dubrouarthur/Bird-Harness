"""A Git view can accompany source reads. A commit must stay separate."""
import pytest

from birds import standalone as b
from birds.canvas import work_evidence as rules
from birds.harness import guard


def call(name, **args):
    return {"type": "function", "function": {"name": name, "arguments": args}}


def accepts(*actions):
    reply = {"choices": [{"message": {"tool_calls": list(actions)},
                          "finish_reason": "tool_calls"}]}
    return not b.decode_response(reply, diagnostics=True, repo_tools=True)[2].get("incomplete_tool_batch")


def read(path="src.py"):
    return call("project_read", path=path)


@pytest.mark.parametrize("index", range(3))
@pytest.mark.parametrize("cmd", ("git status", "git status --short", "git diff --stat", "git diff --check"))
def test_one_exact_git_view_with_reads(index, cmd):
    actions = [read(), read("test.py")]
    actions.insert(index, call("project_run", command=cmd))
    assert accepts(*actions)


@pytest.mark.parametrize("cmd", ("git status", "git diff --stat"))
def test_no_scope_inference(cmd):
    view = call("project_run", command=cmd)
    assert not accepts(view, view)
    assert not accepts(view, call("project_read", path=None))
    assert not accepts(view, call("project_write", path="test.py", content="changed"))
    assert not accepts(read(), call("project_run", command=cmd, directory="other"))
    assert not accepts(read(), call("project_run", command=cmd, timeout_s=120))


@pytest.mark.parametrize("cmd", ("git commit -m repair -- src.py", "git add -- src.py", "git push", "pytest", "git diff --check\n",
                                 "git status; git diff", "git status --short > status.txt", "git status && true", "git status --shortx",
                                 "git diff --stat -- src.py", "git fetch", "git log"))
def test_no_batching_other_commands(cmd):
    view = call("project_run", command=cmd)
    assert not accepts(read(), view, read("test.py"))


@pytest.mark.parametrize("msg", ["'fix #123'", '"fix #123 + 2!"', '"don\'t drop the test"', "'fix #123?'"])
def test_issue_reference_is_not_a_stall(msg):
    project, mem = _fixture_state()
    req = {"command": f"git commit -m {msg} -- app.py"}
    assert rules.local_delivery(project, mem, "r1", req)
    assert not rules.local_delivery(project, mem, "stale", req)
    assert not rules.local_delivery(project, mem, "r1", {"command": req["command"] + " extra.py"})
    assert not rules.local_delivery(project, mem, "r1", {"command": req["command"] + " && git status"})
    assert not rules.local_delivery(project, mem, "r1", {"command": req["command"] + "\n"})
    assert not rules.local_delivery(project, dict(mem, delivered_at_limit=True), "r1", req)
    project["check_evidence"]["test"]["status"] = "fail"
    assert not rules.local_delivery(project, mem, "r1", req)


def _fixture_state():
    receipt = {"head": "r1", "command": "git diff --stat", "ok": True, "complete": True, "exit": 0}
    suite = {"status": "ok", "head": "r1", "confirmed_summary": True}
    return ({"made": ["r1"], "head": "r1", "last_run": receipt, "check_evidence": {"test": suite}},
            {"files": {"app.py": "write"}})


@pytest.mark.parametrize("msg", ["#123", '"$HOME"', '"fix #123" -a', '"hello\\nworld"', '"hi" -m "again"', "' '"])
def test_literal_subject_only(msg):
    project, mem = _fixture_state()
    assert not rules.local_delivery(project, mem, "r1", {"command": f"git commit -m {msg} -- app.py"})


def test_blank_row_cannot_erase_progress():
    previous = [{"id": "1", "text": "Verify", "status": "in_progress"}]
    state = {"todos": previous.copy()}
    request = {"todos": [{"text": "Good row", "status": "pending"}, {"text": " \n ", "status": "done"}]}
    assert not accepts(call("todo_write", **request))
    with pytest.raises(guard.ToolError):
        rules.save_plan(state, request)
    assert state["todos"] == previous
