"""Selection and observation diagnostics must neither run tests nor grant credit."""
import copy
import hashlib
import json
import pytest
from birds import standalone as cli
from birds.canvas import work, work_evidence as rules


def view(mem, command, *, text="private observation", head="r1", cwd="repo", **flags):
    args = dict(command=command, directory=cwd)
    receipt = {**args, "complete": True, "ok": True, "exit": 0, "head": head, **flags}
    project = dict(head=head, made=[head], last_run=receipt)
    before = copy.deepcopy(project)
    note = rules.verification_cycle(project, mem, args, receipt, text)
    assert project == before
    assert "private" not in repr(mem) + note
    assert "repo" not in repr(mem)
    return note


@pytest.mark.parametrize("base", [
    "go test -run TestPrivate", "cd /work && go test ./... -run=TestPrivate",
    "pytest tests/a.py::test_private", "python3 -m pytest -k private",
    "node --test --test-name-pattern=private", "npx jest -t private",
])
def test_cycle_is_advisory_once(base):
    mem = {}
    notes = [view(mem, f"{base}{n} 2>&1 | tail -10") for n in range(12)]
    assert [i for i, t in enumerate(notes) if t] == [3]
    assert "enclosing package" in notes[3] and "permits" in notes[3]
    assert len(mem["verification_window"][1]) == 8


def test_observation_depends_on_revision_and_output():
    mem = {}
    for c, h, out in (("pytest -q", "r1", "one"), ("pytest -q", "r1", "two"),
                      ("pytest -q", "r2", "two"), ("pytest -v", "r2", "two")):
        assert not view(mem, c, head=h, text=out)
    assert "unchanged" in view(mem, "pytest -q", head="r2", text="two")
    assert not view(mem, "pytest -q", head="r2", text="two")


@pytest.mark.parametrize("extra", [
    {"unverified": True}, {"ok": False}, {"complete": False}, {"background": True},
    {"timed_out": True}, {"suite_issue": "conflict"}, {"error": "broken"},
    {"exit": False}, {"changed_during_run": True}, {"empty_suite": True},
    {"text": "FAIL\nmore"}, {"text": "--- FAIL: TestOne (0.214s)\n"},
])
def test_dont_redirect_a_failure(extra):
    mem = {}
    for i in range(5):
        assert not view(mem, "go test -run TestOne", **extra)
    assert not mem


def test_scope_and_revision():
    mem = {}
    for i in range(3):
        assert not view(mem, f"pytest -k Test{i}")
    assert not view(mem, "pytest", head="r1")
    assert not view(mem, "pytest -k Test9", head="r1")
    assert not view(mem, "pytest -k Test9", head="r2")
    assert not view(mem, "pytest -k Test9", head="r2", cwd="new")
    assert not view(mem, "echo 'go test -run Test9'")


def test_go_failure_set_ignores_durations_not_subtests():
    def sig(title, elapsed):
        return work.failed_checks(f"    --- FAIL: TestCase/{title} ({elapsed}s)\nFAIL\tx\t1.23s", "")
    assert sig("A", "1.02") == sig("A", "12.35") != sig("B", "1.02")
    assert work.failed_checks("--- FAIL: TestCase/A (0.001s)", "")
    assert not work.failed_checks("--- PASS: TestCase/A (0.001s)", "")


def test_real_loop_single_prompt_no_injected_call(monkeypatch):
    oid = "a"*40
    ref = hashlib.sha256(b"main").hexdigest()
    commands, writes, evidence = [], [], []
    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "before"}
        if kind == "git_receipt":
            return dict(head="before", status="clean", oid=oid, branch="main",
                        ref=ref, branches={ref: oid}, changed=False)
        if kind == "project_write":
            writes.append(1)
            return dict(head="changed", output="Saved")
        assert kind == "project_run"
        commands.append(args["command"])
        return dict(head="changed", output="Test case summary", exit=0, timed_out=False)
    def send(payload, timeout):
        evidence.append("enclosing package" in json.dumps(payload["messages"]))
        i = len(commands)
        if i >= 5 or not payload.get("tools"):
            return dict(choices=[dict(message=dict(content="Review."), finish_reason="stop")])
        fn = (dict(name="project_run", arguments={"command":f"go test -run Example{i} | tail -5"})
              if writes else dict(name="project_write", arguments={"path":"x.go", "content":"package x\n"}))
        call = dict(type="function", id=f"op{len(evidence)}", function=fn)
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])
    monkeypatch.setattr(cli.Project, "rpc", rpc)
    result = cli.session("Fix calc on a new branch from main and commit your changes.",
                         model="fixture", effort="high", transport=send, external_limits=True, prefix=["env"])
    assert len(commands) == 5 and len(writes) == 1
    assert any(evidence) and result["work_counters"]["selection_review"] == 1
    assert result["outstanding"]
