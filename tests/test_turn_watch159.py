"""Complete model turns, never individual tool calls, constitute the clock."""

import pytest

from birds.canvas.turn_watch import TurnWatch


def observe(watch, action="a", result="ok", changed=False):
    return watch.observe((action,), (result,), changed=changed)


def test_stable_repeat_once_per_episode():
    watch = TurnWatch()
    assert [observe(watch) for _ in range(12)] == [""] * 3 + ["repeat"] + [""] * 8
    assert [observe(watch, result="new") for _ in range(4)] == [""] * 3 + ["repeat"]


def test_alternation_once_even_when_phase_flips():
    watch = TurnWatch()
    outputs = [observe(watch, action, action + "-result") for action in "ab" * 10]
    assert outputs == [""] * 5 + ["cycle"] + [""] * 14
    assert observe(watch, "a", "different") == ""
    assert [observe(watch, a, a + "-result") for a in "bababa"] == [""] * 5 + ["cycle"]


def test_errors_need_matching_actions_and_observations():
    watch = TurnWatch()
    assert [observe(watch, result=f"error:{i}") for i in range(20)] == [""] * 20
    assert [observe(watch, str(i), "error:same") for i in range(20)] == [""] * 20
    assert [observe(watch, result="error:same") for _ in range(6)] == ["", "", "errors", "", "", ""]
    assert [observe(watch, result="error:new") for _ in range(3)] == ["", "", "errors"]


def test_new_observations_never_count_as_a_stable_cycle():
    watch = TurnWatch()
    for n in range(24):
        assert observe(watch, "a", f"value-{n}") == ""
        assert observe(watch, "b", "same") == ""
    # A single action observing a changing environment is not an A/B cycle.
    assert not any(observe(watch, "poll", r) for r in ("busy", "idle") * 12)


def test_each_parallel_group_is_one_attempt():
    watch = TurnWatch()
    assert [watch.observe(("a",) * 8, ("error:x",) * 8, changed=False)
            for _ in range(4)] == ["", "", "errors", ""]
    assert [watch.observe(("a", "b"), ("error:x", "ok"), changed=False)
            for _ in range(4)] == ["", "", "", "repeat"]
    for i in range(8):
        assert watch.observe(("a", "b"), ("error:x", str(i)), changed=False) == ""


def test_group_boundaries_and_order_are_significant():
    watch = TurnWatch()
    for _ in range(3):
        assert watch.observe(("ab", "c"), ("x", "y"), changed=False) == ""
    assert watch.observe(("a", "bc"), ("x", "y"), changed=False) == ""
    assert watch.observe(("ab", "c"), ("y", "x"), changed=False) == ""
    assert watch.observe(("ab", "c"), ("x", "y"), changed=False) == ""


@pytest.mark.parametrize("actions, results, changed", [
    (("a",), ("ok",), True), (("a",), ("ok",), None),
    ((), (), False), (("a", "b"), ("ok",), False),
    (("",), ("ok",), False), (("a",), ("",), False),
    (("a",), ("error:",), False), (("a",), (None,), False),
    ("a", ("ok",), False), (("a",), "ok", False),
])
def test_progress_or_missing_information_is_a_barrier(actions, results, changed):
    watch = TurnWatch()
    for _ in range(3):
        assert observe(watch) == ""
    assert watch.observe(actions, results, changed=changed) == ""
    assert [observe(watch) for _ in range(4)] == ["", "", "", "repeat"]
    assert watch.observe(actions, results, changed=changed) == ""
    assert [observe(watch) for _ in range(4)] == ["", "", "", "repeat"]


def test_memory_is_bounded_and_silent(capsys):
    watch, second = TurnWatch(), TurnWatch()
    for i in range(1000):
        assert observe(watch, "private-action", f"private-observation-{i}") == ""
    assert len(watch._recent) == 6
    assert all(len(k) == 32 and isinstance(k, bytes) for pair in watch._recent for k in pair)
    assert not second._recent
    assert capsys.readouterr() == ("", "")
