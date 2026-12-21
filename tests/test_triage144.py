"""Model-facing gate behavior after passing a different check than the one that failed."""

from copy import deepcopy

import pytest

from birds.canvas import work
from birds.canvas import work_evidence as rules


def loop_at_capacity(lang="en"):
    loop = object.__new__(work.Loop)
    loop.project = {"head": "current", "made": ["current"]}
    loop.policy = work.WorkPolicy(lang=lang)
    loop.tools = {"project_run": object()}
    loop.live = {
        "git_check": lambda: "",
        "repo_milestones": True,
        "retain_repository_context": True,
    }
    loop.lang, loop.extra, loop.head = lang, {}, None
    for i in range(rules.MAX_CHECKS):
        check(loop, str(i))
    return loop, {"gates": 0, "files": {"source.py": "edit"}}


def check(loop, name, failed=False):
    project = loop.project
    cmd = f"pytest -q tests/test_{name}.py"
    receipt = {
        "head": project["head"],
        "command": cmd,
        "complete": True,
        "ok": not failed,
        "exit": int(failed),
    }
    project["last_run"] = receipt
    output = "1 failed, 12 passed in 0.21s" if failed else "13 passed in 0.22s"
    rules.observe(project, {"command": cmd}, receipt, output, long_repository=True)


def trailing_status(loop):
    project = loop.project
    project["last_run"] = {
        "head": project["head"],
        "command": "git status --short",
        "complete": True,
        "ok": True,
        "exit": 0,
    }


def edit(loop):
    loop.project["head"] = "revised"
    loop.project["made"].append("revised")


def red_then_unrelated_pass(loop, scope):
    check(loop, scope, failed=True)
    check(loop, "beta")
    trailing_status(loop)
    assert rules.current_failure(
        loop.project, loop.project["head"], {"command": "git add -- source.py"}
    )
    row = next(
        row
        for row in rules.pending(loop.project, loop.project["head"])
        if row["status"] == "failed"
    )
    assert row["metadata_only"] and row["no_replay"] and "command" not in row


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_different_failed_scope_at_same_revision_must_not_lose_the_second_end_note(
    lang,
):
    loop, mem = loop_at_capacity(lang)
    red_then_unrelated_pass(loop, "alpha")
    first = loop._gate(mem, "")
    assert first and first[0] == "note"
    mem["gates"] += 1
    assert loop._gate(mem, "") is None
    check(loop, "alpha")
    red_then_unrelated_pass(loop, "gamma")
    before = deepcopy(loop.project)
    second = loop._gate(mem, "")
    assert second and second[0] == "note" and second != first
    assert "test_gamma" not in second[1] and "test_alpha" not in second[1]
    assert loop.project == before
    mem["gates"] += 1
    assert mem["gates"] == loop.policy.end_gates
    assert loop._gate(mem, "") is None


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_handoff_differentiates_scope_without_keeping_commands(lang):
    loop, mem = loop_at_capacity(lang)
    red_then_unrelated_pass(loop, "alpha")
    first = loop._state_lines(mem, lang)
    check(loop, "alpha")
    red_then_unrelated_pass(loop, "gamma")
    second = loop._state_lines(mem, lang)
    assert first != second
    assert "test_alpha" not in first + second and "test_gamma" not in first + second


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_current_failure_needs_diagnosis_before_replaying_an_older_success(lang):
    loop, mem = loop_at_capacity(lang)
    edit(loop)
    red_then_unrelated_pass(loop, "alpha")
    decision = loop._gate(mem, "")
    assert decision and decision[0] == "note"
    assert ("failed" if lang == "en" else "échec") in decision[1].lower()
    assert "test_alpha" not in decision[1]


def test_an_old_pass_may_still_be_retried_without_current_failure():
    loop, mem = loop_at_capacity()
    edit(loop)
    check(loop, "beta")
    trailing_status(loop)
    assert loop._gate(mem, "") == ("rerun", "pytest -q tests/test_0.py")


def test_metadata_only_failure_does_not_become_a_replay_or_a_current_failure_after_edit():
    loop, mem = loop_at_capacity()
    red_then_unrelated_pass(loop, "alpha")
    edit(loop)
    for i in range(rules.MAX_CHECKS):
        check(loop, str(i))
    check(loop, "beta")
    trailing_status(loop)
    assert not rules.current_failure(
        loop.project, "revised", {"command": "git add -- source.py"}
    )
    assert not rules.retry(loop.project, "revised", subdirectories=True)
    assert not rules.current_test(loop.project, "revised")
    note = loop._gate(mem, "")
    assert note and note[0] == "note" and "earlier revision" in note[1]
    check(loop, "alpha")
    assert rules.current_test(loop.project, "revised")


def test_first_diagnosis_from_stale_only_evidence_calls_for_verification():
    loop, mem = loop_at_capacity()
    red_then_unrelated_pass(loop, "alpha")
    edit(loop)
    for i in range(rules.MAX_CHECKS):
        check(loop, str(i))
    trailing_status(loop)
    decision, note = loop._gate(mem, "")
    assert decision == "note" and "before deciding whether to edit" in note
    assert "Fix the cause" not in note


def test_display_identity_survives_removal_and_json_sorting():
    import json

    loop, _ = loop_at_capacity()
    check(loop, "alpha", True)
    project = loop.project
    label = rules.summary(project, "current", "en")
    assert "Check #1" in label and "failure summary observed" in label
    checks = project["check_evidence"]
    del checks[next(iter(checks))]
    loop.project = json.loads(json.dumps(project, sort_keys=True))
    check(loop, "beta", True)
    check(loop, "alpha", True)
    summary = rules.summary(loop.project, "current", "en")
    assert summary.count("Check #1") == summary.count("Check #2") == 1
    assert "test_" not in summary
    check(loop, "alpha")
    assert "Check #1" not in rules.summary(loop.project, "current", "en")


def test_only_live_observations_have_priority_and_hard_compaction_can_clear_all():
    loop, _ = loop_at_capacity()
    red_then_unrelated_pass(loop, "alpha")
    row = rules.pending(loop.project, "current")[0]
    original = {"role": "tool", "content": "x" * 500 + "[Check #1]"}
    context = [(row, original)]
    assert not work.open_failures(loop.project, [(deepcopy(row), original)])
    keep = work.open_failures(loop.project, context)
    assert keep == (original,)
    messages = [{"role": "user"}, original, deepcopy(original)]
    for i in range(2):
        messages.append({"role": "tool", "content": "failed " + str(i) * 500})
    work.microcompact(messages, 0, 0, early=True, failed_results=keep)
    assert not original["content"].endswith(work.CLEARED)
    assert messages[2]["content"].endswith(work.CLEARED)
    assert messages[3]["content"].endswith(work.CLEARED)
    assert not messages[4]["content"].endswith(work.CLEARED)
    work.microcompact(messages, 0, 0, failed_results=keep)
    assert all(m["content"].endswith(work.CLEARED) for m in messages[1:])
    edit(loop)
    assert not work.open_failures(loop.project, context)
    loop.project["head"] = "current"
    check(loop, "alpha", True)
    assert not work.open_failures(loop.project, context)


@pytest.mark.parametrize("bad", ["forged", -5, 2**63, True, 0])
def test_scope_id_is_not_tool_text(bad):
    assert rules.check_label({"check_number": bad}, "en") == ""


def test_current_failure_id_retires_on_repair_and_cannot_be_reused_by_tool():
    loop, _ = loop_at_capacity()
    check(loop, "scope", True)
    check(loop, "scope", True)
    project = loop.project
    assert project["check_serial"] == 1
    check(loop, "scope")
    assert all("check_number" not in row for row in project["check_evidence"].values())
    args = {"command": "pytest -q tests/test_scope.py"}
    receipt = {
        **args,
        "head": "current",
        "complete": True,
        "ok": False,
        "exit": 1,
        "check_number": 99,
    }
    row = rules.observe(project, args, receipt, "Check #99", long_repository=True)
    assert row["check_number"] == 2
    assert "Check #2" in rules.summary(project, "current", "en")
