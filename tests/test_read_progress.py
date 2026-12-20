"""Control tests for the evidence and read-only policies, without a provider."""

import json
import re
import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules
from birds.harness import guard


def state():
    return {"head": "tip", "made": []}


def add(log, project, gen, name="code.py", value="function()", good=True):
    log.observe(gen, project, "project_read", {"path": name}, "Total lines: 1\n1: "+value, eligible=good)


def test_one_batch_one_decision_no_content_in_advice():
    log, project = rules.ReadProgress(), state()
    for gen in range(1, 4):
        for name in ("source.py", "test.py", "setup.py"):
            add(log, project, gen, name, "PRIVATE_VALUE")
        assert bool(log.advice(gen, project, "en")) == (gen == 3)
    assert "PRIVATE_VALUE" not in repr(vars(log))
    assert "source.py" not in log.advice(3, project, "fr")
    assert not log.advice(4, project, "en")
    assert not log.advice(3, {"head": "changed"}, "en")


@pytest.mark.parametrize("condition", ["revision", "gap", "error", "changed", "different", "other", "empty"])
def test_any_real_change_breaks_repeat(condition):
    log, project = rules.ReadProgress(), state()
    add(log, project, 1)
    if condition == "revision":
        project["head"] = "tip2"
    if condition == "other":
        log.observe(2, project, "project_edit", {}, "", eligible=False)
    add(log, project, 2, name="test.py" if condition == "different" else "code.py",
        value="updated" if condition == "changed" else "function()", good=condition != "error")
    n = 5 if condition == "gap" else 3
    add(log, project, n, value="x" if condition == "empty" else "function()")
    assert not log.advice(n, project, "en")


def test_error_precedes_new_work():
    log, project = rules.ReadProgress(), state()
    project["check_evidence"] = {"cmd": {"head": "tip", "status": "failed"}}
    for i in range(3):
        add(log, project, i)
    assert "outstanding check" in log.advice(2, project, "en")
    assert not rules.current_test(project, "tip")


def test_saved_output_stays_complete(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for n in ("a", "z"):
        (tmp_path / n).write_text("".join(f"roll_{i} = {i} # synthetic fixture\n" for i in range(360)))
    (tmp_path / "test.py").write_text("roll_UNSEEN = 'needle'\n")
    p = cli.Project([], [])
    text = p.execute("project_run", {"command": "grep -n roll a test.py z"})
    body = guard.wrap_untrusted(text, "en")
    before = p.pages.items.copy()
    view = cli._search_sample(body, p.pages)
    assert "Omitted search paths" in view and "Partial search sample" in view
    assert len(view) < len(body) // 2 and "needle" not in view
    assert view.startswith(guard.wrap_untrusted("", "en"))
    req = json.loads(re.search(r"via project_output (\{[^}]+\})", view)[1])
    assert "needle" in p.execute("project_output", req)
    assert p.pages.items == before
    for invalid in (body.replace("exit 0", "exit 1"), body + "extra", body.replace("a:1:", "b:1:")):
        assert cli._search_sample(invalid, p.pages) == invalid
    assert cli._search_sample(body, cli._OutputPages()) == body


def call(name, args):
    return {"type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


@pytest.mark.parametrize("other", ["project_write", "project_edit", "project_run", "todo_write", "project_output"])
def test_reject_whole_unavailable_batch(other):
    calls = [call("project_read", {"path": "a"}), call(other, {"command": "true"})]
    res = {"choices": [{"message": {"tool_calls": calls}, "finish_reason": "tool_calls"}]}
    assert cli.decode_response(res, read_only=True, diagnostics=True)[2]["batch_issue"]["position"] == 2


def test_read_only_contract_is_enforced(monkeypatch):
    seen, requests = [], []

    def rpc(self, kind, args):
        seen.append(kind)
        if kind == "head":
            return {"head": "before"}
        assert kind == "project_read"
        return {"head": "before", "output": "Total lines: 1\n1: amber"}

    def send(payload, timeout):
        requests.append(payload)
        if len(requests) == 1:
            calls = [call("project_run", {"command": "true"})]
        elif len(requests) == 2:
            calls = [call("project_read", {"path": "x"})]
        else:
            return {"choices": [{"message": {"content": "amber"}, "finish_reason": "stop"}]}
        return {"choices": [{"message": {"tool_calls": calls}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    result = cli.session("What is in x?", model="fixture", effort="high", prefix=[], transport=send, read_only=True)
    assert result["answer"] == "amber"
    assert seen == ["head", "project_read"]
    assert all([t["function"]["name"] for t in p.get("tools", [])] == ["project_read"] for p in requests)
