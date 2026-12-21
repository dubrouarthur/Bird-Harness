"""Advice never executes an operation or imports shell, model or repository text."""

from itertools import product

import pytest

from birds.canvas.short_repair import hint


def test_first_cut_on_inspection_respects_known_failure_and_test_scope():
    first = hint("reproduce", prior_edit=False, test_requested=True)
    assert first.index("known failure") < first.index("Otherwise")
    assert "untried requested check" in first
    without_tests = hint("reproduce", prior_edit=False, test_requested=False)
    assert "affected lines" in without_tests
    assert "check" not in without_tests and "test" not in without_tests


@pytest.mark.parametrize("edited,requested,again", list(product((False, True), repeat=3)))
def test_failure_is_evidence_even_if_no_file_was_edited(edited, requested, again):
    text = hint("failed", prior_edit=edited, test_requested=requested, interrupted_twice=again)
    assert "failure" in text
    assert "test" not in text and "check" not in text and "reproduce" not in text
    assert ("Keep the patch" in text) is edited
    if edited:
        assert "Do not rerun unchanged code" in text


def test_second_cut_before_edit_avoids_another_reproduction_request():
    text = hint("reproduce", prior_edit=False, test_requested=True, interrupted_twice=True)
    assert "one short" in text and "affected lines" in text
    assert "check" not in text and "test" not in text


def test_new_revision_is_distinct_from_delivery_review():
    verify = hint("check", prior_edit=True, test_requested=True)
    assert "Keep the patch" in verify and "still missing on this revision" in verify
    review = hint("review", prior_edit=True, test_requested=True)
    assert "delivery" in review and "answer briefly" in review
    assert "Do not replay" in review


@pytest.mark.parametrize("reason", ["reproduce", "slice", "failed", "check", "review"])
def test_bounded_fixed_hints_or_abstention(reason):
    for edited, requested, again in product((False, True), repeat=3):
        text = hint(reason, prior_edit=edited, test_requested=requested, interrupted_twice=again)
        applicable = (
            reason == "failed"
            or (reason in ("reproduce", "slice") and not edited)
            or (reason in ("check", "review") and edited and requested)
        )
        assert bool(text) is applicable
        if text:
            assert len(text) < 160 and "one " in text and "permitted" in text
            assert all(x not in text for x in ("git ", "project_write", "rewrite", "plan", "\n"))


@pytest.mark.parametrize(
    "reason",
    ["guarded", "command", "evidence", "gap", "receipt", "failed\nprivate", "FAILED", None, []],
)
def test_no_heuristic_conversion_or_untrusted_content(reason):
    assert hint(reason, prior_edit=False, test_requested=True) == ""


@pytest.mark.parametrize("key", ["prior_edit", "test_requested", "interrupted_twice"])
def test_input_flags_cannot_be_inferred_from_truthiness(key):
    flags = dict(prior_edit=False, test_requested=True, interrupted_twice=False)
    flags[key] = "false"
    assert hint("failed", **flags) == ""
