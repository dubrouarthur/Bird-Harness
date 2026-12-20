"""Manual probes and failed checks remain distinct on long project tasks."""
import copy
import pytest
from birds.canvas import work_evidence as ev


@pytest.mark.parametrize("cmd", ("go run ./cmd --example", "cargo run", "dotnet run", "node -e 0", "python3 -c pass"))
def test_advice_only(cmd):
    project = dict(head="r", made=["r"], check_evidence={"k": dict(status="unknown", head="r")},
                   last_run=dict(command=cmd, head="r", complete=True, ok=True, exit=0))
    before = copy.deepcopy(project)
    mem = {}
    def hint(n):
        return ev.first_check_hint(project, mem, n, "project_run")
    for n in (1, 2, 2, 3):
        assert not hint(n)
    assert "repeatable assertions" in hint(4)
    assert cmd not in repr(mem)
    for n in range(5, 11):
        assert not hint(n)
    assert before == project and not ev.current_test(project, "r")
    assert mem["example_test_hint"] == 1


@pytest.mark.parametrize("delta", [dict(ok=False), dict(background=True), dict(complete=False), dict(head="old"),
                                   dict(truncated=True), dict(changed_during_run=True), dict(timed_out=True),
                                   dict(capture_incomplete=True), dict(command="go test -run T")])
def test_examples_do_not_convert_uncertainty_to_evidence(delta):
    run = dict(command="go run .", head="r", complete=True, ok=True, exit=0)
    project = dict(head="r", made=["r"], check_evidence={"k": dict(status="unknown", head="r")},
                   last_run={**run, **delta})
    mem = {}
    for n in range(1, 8):
        assert not ev.first_check_hint(project, mem, n, "project_run")
    assert not mem.get("example_test_hint")


def test_revision_changes_reset_count():
    mem = {}
    for n in range(1, 8):
        rev = str(n)
        project = dict(head=rev, made=[rev], check_evidence={"k": dict(status="unknown", head="r")},
                       last_run=dict(command="go run .", head=rev, complete=True, ok=True, exit=0))
        assert not ev.first_check_hint(project, mem, n, "project_run")
    assert not mem.get("example_test_hint")
