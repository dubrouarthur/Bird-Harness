"""An explicit successful suite and permission to run it again are independent."""

import json
import pytest
from birds.canvas import work_evidence as rules

GO = """=== RUN   TestAdd
--- PASS: TestAdd (0.00s)
PASS
ok\texample.org/app\t0.002s
"""
SUITE = "go test -v ./..."


def observe(project, cmd, output=GO, *, large=True, **updates):
    args = {"directory": "src", "command": cmd}
    receipt = dict(**args, head=project["head"], exit=0, ok=True, complete=True)
    receipt.update(updates)
    project["last_run"] = receipt
    rules.observe(project, args, receipt, output, long_repository=large)


def fill(project, n, large=True):
    for i in range(n):
        observe(
            project,
            f"go test -v -run TestAdd{i}",
            GO.replace("TestAdd", f"TestAdd{i}"),
            large=large,
        )


@pytest.mark.parametrize("n", [11, 12, 13, 35, 127])
def test_order_independent_foreground_summary(n):
    p = {"head": "r1", "made": ["r1"]}
    fill(p, n)
    assert not rules.current_test(p, "r1")
    p.update(head="r2", made=["r1", "r2"])
    observe(p, SUITE)
    assert len(rules.pending(p, "r2")) == n and not rules.current_test(p, "r2")
    fill(p, n)
    assert len(rules.pending(p, "r2")) == 0
    assert rules.current_test(p, "r2")
    if n >= 12:
        row = list(p["check_evidence"].values())[n]
        assert row["no_replay"] and row["confirmed_summary"]
        assert not {"command", "directory", "baseline"} & set(row)
        assert not any(
            token in json.dumps(row) for token in ("TestAdd", "example.org", "./...")
        )
        p = json.loads(json.dumps(p))
        observe(p, SUITE)
        assert rules.current_test(p, "r2")
        p["head"] = "r3"
        assert not rules.current_test(p, "r3")
        assert not rules.retry(p, "r3", subdirectories=True)


@pytest.mark.parametrize(
    "flags",
    [
        {"unverified": True},
        {"capture_incomplete": True},
        {"timed_out": True},
        {"complete": False},
        {"changed_during_run": True},
        {"exit": True},
        {"exit": 1},
        {"ok": False},
        {"empty_suite": True},
        {"clipped": True},
        {"truncated": True},
        {"error": True},
        {"head": "past"},
        {"omitted": True},
    ],
)
def test_uncertain_receipt_never_confirms(flags):
    p = {"head": "r1", "made": ["r1"]}
    fill(p, 12)
    observe(p, SUITE, **flags)
    row = list(p["check_evidence"].values())[-1]
    assert not row.get("confirmed_summary") and not rules.current_test(p, "r1")
    assert row["no_replay"] and not {"command", "directory"} & set(row)


@pytest.mark.parametrize(
    "output",
    [
        "",
        GO + "FAIL\n",
        GO.replace("0.002s", "(cached)"),
        "ok\tpkg\t0.001s",
        GO + "?\tpkg [no test files]\n",
    ],
)
def test_summary_not_process_status(output):
    p = {"head": "r1", "made": ["r1"]}
    fill(p, 12)
    observe(p, SUITE, output)
    assert not rules.current_test(p, "r1")


def test_mutation_never_turns_into_a_capacity_only_exclusion():
    p = {"head": "r1", "made": ["r1"]}
    fill(p, 12)
    observe(p, SUITE, changed_during_run=True)
    observe(p, SUITE)
    assert not rules.current_test(p, "r1")


def test_regular_sessions_still_overflow():
    p = {"head": "r1", "made": ["r1"]}
    fill(p, 12, False)
    observe(p, SUITE, large=False)
    assert p["check_overflow"] and not rules.current_test(p, "r1")


def test_independent_failed_or_stale_check_still_blocks():
    p = {"head": "r1", "made": ["r1"]}
    fill(p, 12)
    observe(p, SUITE)
    observe(p, "go test -v -run TestAdd0", "FAIL\n", exit=1, ok=False)
    assert not rules.current_test(p, "r1")
    assert len(rules.pending(p, "r1")) == 1
