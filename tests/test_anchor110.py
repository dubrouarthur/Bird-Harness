"""An approximate location is only a way to inspect a refused edit."""
import pytest

from birds.canvas import exactedit as edit


def test_repeated_code_outside_the_eight_candidate_window():
    want = ["if condition:", "    alpha()", "    beta()", "    gamma()", "    delta()"]
    distractor = [want[1], want[0], want[4], want[2], want[3]]
    target = [*want[:2], "    repaired_value()", *want[3:]]
    lines = distractor * 9 + target
    assert edit._nearest(lines, "\n".join(want))[0] == (45, 50)
    source = "\n".join(lines)
    with pytest.raises(edit.EditError) as miss:
        edit.apply(source, [{"old": "repaired_value()", "new": "other_value()"},
                            {"old": "\n".join(want), "new": "should_not_apply()"}])
    assert miss.value.near[0] == (45, 50)
    assert miss.value.missing == 2


@pytest.mark.parametrize("size", [0, 1, 2, 129])
def test_skip_outside_bounds(size):
    assert edit._aligned_hint(["alpha"] * size, ["alpha"] * size) is None


@pytest.mark.parametrize("block", [
    ["...", "    ", "{}#"], ["alpha", "alpha", "beta"],
    ["alpha", "beta", "gamma", "delta", "omega"],
    ["beta", "x" * 513, "absent"],
])
def test_need_independent_support(block):
    assert edit._aligned_hint(["alpha", "beta", "?", "?", "?"], block) is None


@pytest.mark.parametrize("times", [2, 13, 512])
def test_no_arbitrary_winner(times):
    assert edit._aligned_hint(["alpha", "beta", "new"] * times, ["alpha", "beta", "old"]) is None


def test_offsets_are_not_vote_counts():
    assert edit._aligned_hint(["alpha", "other", "beta"], ["alpha", "beta", "old"]) is None
    assert edit._aligned_hint(["ignored", "alpha", "old", "    inner    call"],
                              ["alpha", "missing", "inner call"]) == (1, 4)


def test_hint_does_not_make_an_ambiguous_edit_succeed():
    text = "alpha\nbeta\ngamma\n" * 2
    with pytest.raises(edit.EditError, match="matches 2"):
        edit.apply(text, [{"old": text[:len(text) // 2].strip(), "new": "other"}])


def test_suggested_lines_never_appear_in_cli_error():
    from birds.standalone import _edit_refusal
    with pytest.raises(edit.EditError) as miss:
        edit.apply("alpha\nprivate_data\ngamma", [{"old": "alpha\nbeta\ngamma", "new": "delta"}])
    reason = _edit_refusal(miss.value)
    assert "private_data" not in reason
    assert "Inspect lines 1-3" in reason
