"""A missing verification note never counts as a check or gives permission."""
from copy import deepcopy

import pytest

from birds.canvas import work_evidence as rules


def state(command="pytest -q", **extra):
    receipt = {"head": "A", "ok": True, "exit": 0, "complete": True, "command": command, **extra}
    return {"head": "A", "made": ["A"], "last_run": receipt}


@pytest.mark.parametrize("name", ["project_edit", "project_write"])
def test_prompt_only_on_the_save_when_no_check_exists(name):
    project, mem = state(), {"wrote_at": 27}
    before = deepcopy(project)
    assert not rules.first_check_hint(project, mem, 26, name)
    assert "No test suite" in rules.first_check_hint(project, mem, 27, name)
    assert not rules.first_check_hint(project, mem, 27, name)
    assert not rules.first_check_hint(project, dict(mem,wrote_at=35), 35, name)
    assert not rules.first_check_hint(project, {}, 27, name)
    assert not rules.first_check_hint(project, {"wrote_at":27}, 27, "project_read")
    assert mem == {"wrote_at": 27, "first_check_prompt": 27}
    assert project == before


@pytest.mark.parametrize("cmd,key,snippet", [
    ("cd /root/hide_this && python3 -m pytest -q", "scope_check_prompt", "absolute cd"),
    ("cd /project && pytest -q hide_this 2>&1 | tail -10", "piped_check_prompt", "output filter"),
    ("cd sub && node --test hide_this|head -n 8", "piped_check_prompt", "output filter"),
    ("pytest hide_this | tail", "piped_check_prompt", "output filter"),
])
def test_explain_missing_evidence_only_once_without_copying_inputs(cmd, key, snippet):
    project, mem = state(cmd), {}
    rules.observe(project, {"command":cmd}, project["last_run"], "1 passed in 1.0s")
    before = deepcopy(project)
    note = rules.first_check_hint(project, mem, 12, "project_run")
    assert snippet in note and "hide_this" not in note
    assert not rules.first_check_hint(project, mem, 13, "project_run")
    assert not rules.first_check_hint(project, {**mem,"wrote_at":13}, 13, "project_write")
    assert mem == {key:12}
    assert project == before
    assert not rules.current_test(project,"A")
    assert rules.retry(project,"B",subdirectories=True) is None


@pytest.mark.parametrize("bad", [
    {"complete": False}, {"ok":False}, {"exit":False}, {"exit":1}, {"head":"X"},
    {"unverified":True}, {"background":True}, {"timed_out":True}, {"error":"error"},
    {"changed_during_run":True}, {"empty_suite":True}, {"suite_issue":"conflict"},
])
def test_unreliable_receipts_are_ignored(bad):
    project, mem = state("cd /project && pytest -q", **bad), {}
    assert not rules.first_check_hint(project, mem, 3, "project_run")
    assert mem == {}


@pytest.mark.parametrize("cmd", [
    "pytest", "cd sub && pytest", "cd $HERE && pytest", "cd /project/../ && pytest",
    "cd /project; pytest", "cd /project && pytest -q || true", "cd /project && pytest --collect-only",
    "cd /project && ls", "echo pytest | head", "pytest | tail ; echo x", "pytest | grep a | head",
    "pytest | tail -1 > report", "cd /app && pytest $(id)", "cd /foo && pytest -q\necho x",
])
def test_no_broad_inference_or_rewrite(cmd):
    mem = {}
    assert not rules.first_check_hint(state(cmd), mem, 4, "project_run")
    assert not mem


@pytest.mark.parametrize("field", [
    "steer_pending", "steer_seen", "partial", "resuming_empty", "delivered_at_limit",
    "read_retry_only", "asset_recovery",
])
def test_no_hint_during_steering_or_recovery(field):
    project = state("pytest | tail")
    for action in ("project_edit", "project_run"):
        mem = {field:True, "wrote_at":1}
        assert not rules.first_check_hint(project, mem, 1, action)


@pytest.mark.parametrize("delta", [
    {"script_diagnostic":{"key":"blocked"}}, {"check_overflow":True}, {"head":"other"},
    {"check_evidence":{"a":{"status":"failed"}}}, {"made":[]},
])
def test_do_not_distract_from_previous_evidence(delta):
    assert not rules.first_check_hint({**state(), **delta}, {"wrote_at": 1}, 1, "project_edit")


def test_do_not_doubt_scope_when_the_worker_already_confirmed_it():
    cmd = "cd /private/workspace && pytest -q"
    project = state(cmd, root_cd=True)
    rules.observe(project, {"command":cmd}, project["last_run"], "1 passed in 1.0s")
    assert rules.current_test(project,"A")
    assert not rules.first_check_hint(project, {}, 2, "project_run")
