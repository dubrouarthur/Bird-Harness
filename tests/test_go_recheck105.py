"""An output filter never proves success. A later exact foreground test can resolve its own unknown."""

from birds.canvas import work_evidence as rules
import pytest
import json

GOOD = (
    "=== RUN   TestAdd\n--- PASS: TestAdd (0.00s)\nPASS\nok\texample.org/app\t0.002s\n"
)
BASE = "go test -v ./..."
FOCUS = "go test -v -run TestAdd"


def record(p, command, report=GOOD, directory="src", **flags):
    args = dict(command=command, directory=directory)
    result = dict(**args, head=p["head"], ok=True, complete=True, exit=0)
    result.update(flags)
    p["last_run"] = result
    rules.observe(p, args, result, report, long_repository=True)


def state():
    return dict(head="r1", made=["r1"])


@pytest.mark.parametrize("base", [BASE, FOCUS, "go test -v -run=TestAdd ./pkg"])
@pytest.mark.parametrize(
    "suffix", [" 2>&1 | tail -20", "|head -n 8", " | tail", " | head -15"]
)
def test_filtered_then_verified(base, suffix):
    p = state()
    record(p, base + suffix)
    assert len(rules.pending(p, "r1")) == 1
    assert not rules.current_test(p, "r1") and not rules.retry(
        p, "r1", subdirectories=True
    )
    assert "TestAdd" not in json.dumps(p["check_evidence"])
    record(p, base)
    assert not rules.pending(p, "r1")
    assert len(p["check_evidence"]) == 1
    assert rules.current_test(p, "r1") == (base == BASE)
    assert not rules.retry(p, "r2", subdirectories=True)
    record(p, base + suffix)
    assert len(rules.pending(p, "r1")) == 1
    assert not rules.current_test(p, "r1")


@pytest.mark.parametrize(
    "bad",
    [
        " | tail -10 | head",
        " | cat",
        " || true",
        " | head -3;true",
        " | tail -n +2",
        " | tail > a",
        " | grep x",
        " | head -5 && true",
        " 2>&1 | cat",
    ],
)
def test_not_generic_shell_normalization(bad):
    p = state()
    record(p, BASE + bad)
    record(p, BASE)
    assert rules.pending(p, "r1")
    assert not rules.current_test(p, "r1")


@pytest.mark.parametrize(
    "flags",
    [
        {"timed_out": True},
        {"capture_incomplete": True},
        {"changed_during_run": True},
        {"exit": 1},
        {"exit": True},
        {"unverified": True},
        {"complete": False},
        {"ok": False},
        {"empty_suite": True},
        {"head": "old"},
        {"clipped": True},
        {"truncated": True},
        {"error": True},
    ],
)
def test_unconfirmed_foreground_does_not_clear_filter(flags):
    p = state()
    record(p, BASE + " | tail -24")
    record(p, BASE, **flags)
    assert len(p["check_evidence"]) == 2 and rules.pending(p, "r1")


@pytest.mark.parametrize(
    "next_cmd,directory,output",
    [
        (BASE, "src", GOOD),
        (FOCUS, "other", GOOD),
        (FOCUS + " ./pkg", "src", GOOD),
        (FOCUS, "src", GOOD.replace("TestAdd", "TestOther")),
        (FOCUS, "src", GOOD + "FAIL\n"),
        (FOCUS, "src", GOOD.replace("0.002s", "(cached)")),
        (FOCUS, "src", "ok\tpkg\t0.002s\n"),
        (FOCUS, "src", ""),
        (FOCUS, "src", GOOD + "?\tpkg [no test files]\n"),
    ],
)
def test_scope_and_selection_must_match(next_cmd, directory, output):
    p = state()
    record(p, FOCUS + " 2>&1 | head -n 10")
    record(p, next_cmd, output, directory)
    assert rules.pending(p, "r1")
    assert len(p["check_evidence"]) == 2


def test_keep_other_failures_and_stale_checks():
    p = state()
    record(p, BASE + " | tail -30")
    record(p, "go test -v ./ui", "FAIL", ok=False, exit=1)
    p["head"] = "r2"
    record(p, BASE)
    pending = rules.pending(p, "r2")
    assert len(pending) == 1 and pending[0]["status"] == "failed"
    assert not rules.current_test(p, "r2")


def test_file_mutation_by_filter_stays_open():
    p = state()
    record(p, BASE + " | head", changed_during_run=True)
    record(p, BASE)
    assert len(p["check_evidence"]) == 2
    assert not rules.current_test(p, "r1")


def test_regular_sessions_are_out_of_scope():
    p = state()
    for cmd in (BASE + " | tail -10", BASE):
        args = {"directory": "src", "command": cmd}
        receipt = dict(**args, head="r1", ok=True, complete=True, exit=0)
        rules.observe(p, args, receipt, GOOD)
    assert len(p["check_evidence"]) == 2 and rules.pending(p, "r1")


def test_no_filter_ever_clears_a_direct_failure():
    p = state()
    record(p, BASE, "FAIL", ok=False, exit=1)
    record(p, BASE + " | tail -10")
    assert len(rules.pending(p, "r1")) == 2
    assert any(r["status"] == "failed" for r in rules.pending(p, "r1"))
    assert not rules.current_test(p, "r1")


def test_no_such_thing_as_an_implicit_restart():
    p = state()
    for i in range(18):
        record(p, BASE + " | tail -" + str(i + 1))
    assert len(rules.pending(p, "r1")) == 18
    assert not rules.retry(p, "r1", subdirectories=True)
    record(p, BASE)
    assert len(p["check_evidence"]) == 1
    row = next(iter(p["check_evidence"].values()))
    assert row["no_replay"] and row["confirmed_summary"] and "command" not in row
    assert not rules.retry(p, "r2", subdirectories=True)
