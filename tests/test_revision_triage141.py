"""One set of decisions across the existing prompt paths, without a model."""
from copy import deepcopy

import pytest

from birds.canvas import work_evidence as rules


def evidence(head="old", status="ok"):
    return {"head": head, "runner": "pytest", "status": status, "command": "private text"}


def state(row):
    return {"head": "tip", "made": ["tip"], "check_evidence": {"private key": row}}


def advice(project, path):
    if path == "inspection":
        return rules.inspection_step(project, {"inspection_due": True})
    if path == "repository":
        return rules.repository_step(project, {}, 8)
    if path == "exploration":
        return rules.exploration_note(project, {"source_span": ["tip", 80, 80]}, 80)
    log = rules.ReadProgress()
    for i in range(3):
        log.observe(i, project, "project_read", {"path": "private_file.py"},
                    "Total lines: 1\n1: private value", eligible=True)
    return log.advice(2, project, path)


@pytest.mark.parametrize("path", ["inspection", "repository", "exploration", "en", "fr"])
@pytest.mark.parametrize("status", ["ok", "failed", "changed", "selection", "unproven", "unknown"])
def test_historical_result_is_not_a_present_failure(path, status):
    project = state(dict(evidence(status=status), regression=True))
    before = deepcopy(project)
    note = advice(project, path)
    assert ("version antérieure" if path == "fr" else "earlier revisions") in note
    assert "private" not in note and "échec" not in note and "fail" not in note.lower()
    assert project == before and not rules.current_test(project, "tip")
    assert len(rules.pending(project, "tip")) == 1


@pytest.mark.parametrize("path", ["inspection", "repository", "exploration", "en", "fr"])
@pytest.mark.parametrize("status", ["changed", "collection", "coverage", "selection", "unknown", "failed"])
def test_current_precedes_stale_and_preserves_uncertainty(path, status):
    project = state(evidence(status="failed"))
    project["check_evidence"]["B"] = evidence("tip", status)
    before = deepcopy(project)
    note = advice(project, path)
    if status == "failed":
        assert ("échoué" if path == "fr" else "failed on this revision") in note
    else:
        assert ("incertain" if path == "fr" else "inconclusive") in note
    assert "private" not in note and before == project
    assert not rules.current_test(project, "tip")


@pytest.mark.parametrize("flag", ["script_diagnostic", "check_overflow"])
def test_incomplete_ledger_cannot_establish_stale_only(flag):
    project = state(evidence())
    project[flag] = True
    assert "inconclusive" in advice(project, "exploration")


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_first_four_visible_prioritize_actual_failure_over_old_regressions(lang):
    project = state(evidence(status="failed"))
    for i in range(5):
        project["check_evidence"][i] = dict(evidence(status="failed"), regression=True)
    project["check_evidence"]["current"] = dict(evidence("tip", "failed"), runner="go test")
    before = deepcopy(project)
    result = rules.summary(project, "tip", lang)
    assert result.index("go test") < result.index("pytest") and "+3" in result
    assert "private" not in result and before == project
    assert len(rules.pending(project, "tip")) == 7
