"""Git index and HEAD can advance between two otherwise identical inspections."""

import pytest
import test_git_review143 as base

from birds.canvas import work

checkout = base.checkout
STATUS = base.STATUS
ADD = base.ADD
run = base.run


@pytest.mark.parametrize(
    "query",
    [
        "git diff --cached --name-only",
        "git diff --staged --name-status",
        "git diff --stat -- sample.py",
        "git diff -- sample.py",
        "git diff --cached --stat -- sample.py",
        "git diff --cached -- sample.py",
        "git status --short -- sample.py",
        "git status -sb",
        "git status --porcelain=v1",
        "git status --porcelain=v2 --branch",
        "git  diff --staged --shortstat",
        "git diff --numstat",
    ],
)
def test_review_sees_staging_change(checkout, monkeypatch, query):
    commands = [query, query, ADD, query, query, query]
    seen, counts = run(monkeypatch, commands)
    assert [cmd for cmd, _, _ in seen] == commands[:-1]
    expected = checkout(*query.split()[1:])
    assert seen[0][1] == seen[1][1] != expected == seen[-1][1]
    assert len({h for _, _, h in seen}) == 1
    assert counts["refused_repeat"] == counts["runs_refused"] == 1


@pytest.mark.parametrize(
    "mutation",
    [
        "git reset HEAD -- sample.py",
        "git reset -q HEAD -- sample.py",
        "git reset -q -- sample.py",
        "git restore --staged -- sample.py",
    ],
)
def test_review_sees_index_only_reset(checkout, monkeypatch, mutation):
    checkout("add", "--", "sample.py")
    commands = [STATUS, STATUS, mutation, STATUS]
    seen, counts = run(monkeypatch, commands)
    assert [cmd for cmd, _, _ in seen] == commands
    assert seen[0][1] != seen[-1][1] == checkout("status", "--short")
    assert len({h for _, _, h in seen}) == 1
    assert counts["runs_refused"] == 0


@pytest.mark.parametrize(
    "query",
    [
        "git diff HEAD --stat",
        "git diff --name-only HEAD",
        "git diff HEAD -- sample.py",
        "git rev-parse HEAD",
    ],
)
def test_review_sees_commit(checkout, monkeypatch, query):
    commands = [query, query, base.SAVE, query]
    seen, counts = run(monkeypatch, commands)
    assert [cmd for cmd, _, _ in seen] == commands
    assert seen[0][1] != seen[-1][1] == checkout(*query.split()[1:])
    assert len({h for _, _, h in seen}) == 1
    assert counts["runs_refused"] == 0


@pytest.mark.parametrize(
    "query",
    [
        "git diff HEAD --stat",
        "git rev-parse HEAD",
        "git diff --name-only HEAD",
        "git status -sb | head",
        "git status --short && true",
        "git diff --stat; true",
        "git status -s -- ../elsewhere",
        "git diff --cached -- ../elsewhere",
        "git diff --ignore-space-change",
        "git diff --cached -- sample.py; true",
        "git diff --stat -- sample.py\necho side-effect",
        "git log -1",
    ],
)
def test_unrelated_or_compound_request_stays_blocked(checkout, monkeypatch, query):
    commands = [query, query, ADD, query]
    seen, counts = run(monkeypatch, commands)
    assert [cmd for cmd, _, _ in seen] == commands[:-1]
    assert counts["refused_repeat"] == counts["runs_refused"] == 1


@pytest.mark.parametrize(
    "cmd",
    [
        "git -C sub status",
        "git diff --cached HEAD",
        "git diff --cached --staged",
        "git diff --cached --name-status --stat",
        "git diff --cached --",
        "git diff -- --help",
        "git diff -- --",
        "git diff -- /outside",
        "git diff -- ../outside",
        "git diff -- a/../b",
        "git diff -- file/*",
        "git diff -- /dev/null",
        "git diff --no-index a b",
        "git diff --output=x",
        "git status --short; echo",
        "git rev-parse HEAD && git reset HEAD",
        "git branch",
        "git commit -m stage",
        "git reset HEAD -- x",
        "git status --short\nls",
        "git status -sb -- .git/HEAD",
        "git diff -- sample.py | head",
        "git diff -- " + "x" * 257,
        "git diff -- " + "a " * 17,
        "git diff --name-only -- $(echo x)",
        "git diff -- :(glob)a",
        None,
    ],
)
def test_nonliteral_review_or_mutation_has_no_refresh(cmd):
    assert work._git_observation(cmd) is None


@pytest.mark.parametrize(
    "action",
    [
        "git reset HEAD -- absent",
        "git reset -q HEAD -- sample.py",
        "git reset HEAD -- sample.py",
    ],
)
def test_noop_does_not_create_new_epoch(checkout, monkeypatch, action):
    query = "git status -sb"
    seen, counts = run(monkeypatch, [query, query, action, query])
    assert [cmd for cmd, _, _ in seen] == [query, query, action]
    assert counts["refused_repeat"] == counts["runs_refused"] == 1


def test_same_idle_limit_after_scoped_inspection(checkout, monkeypatch):
    query = "git diff --cached --name-only"
    plan = [query, query] + [f"echo n{i}" for i in range(5)] + [ADD, query]
    seen, counts = run(monkeypatch, plan)
    assert [cmd for cmd, _, _ in seen] == plan[:-1]
    assert counts["refused_idle"] == counts["runs_refused"] == 1
