"""One model-requested suite after inspection. No reservations for arbitrary scripts."""
import pytest

from birds.canvas import work_evidence as rules

SAFE = ["python3 -m unittest -q test_price.PriceTest.test_price",
        "python -m unittest test_price", "go test -v -count=1 ./...", "go test -v",
        "cargo test --locked --offline", "cargo test --locked --offline --workspace",
        "node node_modules/jest/bin/jest.js --runInBand", "node node_modules/vitest/vitest.mjs run"]


@pytest.mark.parametrize("cmd", SAFE)
def test_one_live_check_and_no_replay(cmd):
    args = {"command": cmd}
    p = {"head": "b", "made": ["a", "b"]}
    assert rules.requested_repo_suite(p, args, "b")
    assert not rules.final_suite(p, args, "b")
    assert not rules.requested_repo_suite(p, args, "a")
    assert not rules.requested_repo_suite(p, dict(args, background=True), "b")
    assert not rules.requested_repo_suite(p, dict(args, directory="../"), "b")
    for extra in (dict(check_overflow=True), dict(made=[]), dict(made=["a"])):
        assert not rules.requested_repo_suite({**p, **extra}, args, "b")
    last = dict(args, exit=1, complete=True, ok=False, head="b")
    rules.observe(p, args, last, "Test failed")
    assert not rules.requested_repo_suite(p, {"command": SAFE[0]}, "b")
    assert not rules.replayable(last)
    assert rules.retry(p, "c", subdirectories=True) is None


@pytest.mark.parametrize("cmd", ["pytest", "python3 -m unittest -q --help", "go test -v ./... && true",
    "go test -v ../...", "cargo test", "cargo test --locked --offline --config=demo",
    "node node_modules/vitest/vitest.mjs run\ntrue", "npm test", "npx jest", "pnpm test", "true",
    "python -m unittest .test", "python3 -m unittest tests..x", "python3 -m unittest t;true",
    "go test -v -exec anything", "node node_modules/jest/bin/jest.js --updateSnapshot", "", None, 1])
def test_commands_are_literal_and_narrow(cmd):
    p = {"head": "b", "made": ["b"]}
    assert not rules.requested_repo_suite(p, {"command": cmd}, "b")
