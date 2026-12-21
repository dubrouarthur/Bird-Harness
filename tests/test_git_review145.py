"""Index-only changes can make a third read a genuinely new observation."""

import pytest
import test_git_review143 as base

checkout = base.checkout
STATUS = base.STATUS
run = base.run


@pytest.mark.parametrize("query", [STATUS, "git diff --cached --stat"])
@pytest.mark.parametrize(
    "mutation",
    [
        "git restore --staged -- sample.py",
        "git reset -- sample.py",
        "git rm --cached -- sample.py",
    ],
)
def test_review_after_unstage(checkout, monkeypatch, mutation, query):
    checkout("add", "--", "sample.py")
    plan = [query, query, mutation, query]
    seen, counts = run(monkeypatch, plan)
    assert len({h for _, _, h in seen}) == 1
    latest = checkout(*query.split()[1:])
    assert seen[0][1] == seen[1][1] != latest
    assert [cmd for cmd, _, _ in seen] == plan, counts
    assert seen[-1][1] == latest
    assert not counts["runs_refused"]


@pytest.mark.parametrize(
    "mutation",
    [
        "git restore --staged -- sample.py",
        "git reset -- sample.py",
        "git rm --cached -- missing.py",
    ],
)
def test_noop_or_failed_unstage_cannot_refresh(checkout, monkeypatch, mutation):
    plan = [STATUS, STATUS, mutation, STATUS]
    seen, counts = run(monkeypatch, plan)
    assert seen[0][1] == seen[1][1] == checkout("status", "--short")
    assert [cmd for cmd, _, _ in seen] == plan[:-1]
    assert counts["refused_repeat"] == counts["runs_refused"] == 1
