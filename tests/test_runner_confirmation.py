"""Strong independent suite evidence. All outputs are fixtures, never executed shell commands."""
import json

import pytest

from birds.canvas import work_evidence as rules

JEST = """PASS tests/app.test.js
Test Suites: 1 passed, 1 total
Tests:       2 passed, 2 total
Snapshots:   0 total
Time:        0.428 s
Ran all test suites.
"""
VITE = """ RUN  v3.2.4 /tmp/project
 ✓ tests/app.test.js (2 tests) 4ms

 Test Files  1 passed (1)
      Tests  2 passed (2)
   Start at  17:03:48
   Duration  236ms (transform 24ms, setup 0ms, tests 4ms)
"""
GO = """=== RUN   TestAdd
--- PASS: TestAdd (0.00s)
PASS
ok\texample.org/app\t0.002s
"""
RUST = """    Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
     Running unittests src/lib.rs (target/debug/deps/sample-123)

running 1 test
test tests::add ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
"""
DOC = """   Doc-tests sample
running 0 tests

test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
"""
PAIRS = [("jest --runInBand", JEST), ("vitest run", VITE), ("go test -v ./...", GO), ("cargo test", RUST)]


def record(p, command, report, **fields):
    args = {"command": command, "directory": "src"}
    r = dict(**args, exit=0, head=p["head"], complete=True, ok=True)
    r.update(fields)
    p["last_run"] = r
    rules.observe(p, args, r, report)
    assert not rules.replayable(r)
    assert rules.retry(p, "later", subdirectories=True) is None
    assert not rules.final_suite(p, args, p["head"])
    return r


@pytest.mark.parametrize("cmd,report", PAIRS + [
    ("node node_modules/jest/bin/jest.js --runInBand",
     JEST.replace("Test Suites:", "  ✓ adds (2 ms)\n  ✓ subtracts (1 ms)\nTest Suites:")),
    ("node node_modules/vitest/vitest.mjs run --globals --maxWorkers=1 --no-file-parallelism", VITE),
    ("npx jest --ci", JEST.replace("0 total", "2 passed, 2 total")),
    ("pnpm exec vitest run", VITE), ("yarn jest", JEST), ("cargo test --workspace", RUST + DOC),
    ("go test -race -v -count=1 ./...", GO + GO.replace("app", "second")),
])
def test_confirmation_can_inform_but_cannot_trigger_replay(cmd, report):
    p = {"head": "h0", "made": []}
    colored = "\x1b[32m" + report.replace("\n", "\r\n") + "\x1b[0m"
    record(p, cmd, "exit 0\n" + colored)
    assert rules.current_test(p, "h0")
    row, = p["check_evidence"].values()
    assert row["confirmed_summary"] and row["baseline"] == "h0"
    assert not {"command", "directory"}.intersection(row)
    assert "app.test" not in json.dumps(row)
    p.update(head="h1", made=["h1"])
    assert not rules.current_test(p, "h1")
    assert record(p, cmd, "Failed", exit=1, ok=False)["regression"]
    assert "régression possible" in rules.summary(p, "h1", "fr")
    assert "possible regression" in rules.summary(p, "h1", "en")
    record(p, cmd, report + "[exit code 0]")
    assert rules.current_test(p, "h1") and not rules.summary(p, "h1", "fr")


@pytest.mark.parametrize("cmd,report", PAIRS)
@pytest.mark.parametrize("kw", [
    {"complete": False}, {"head": "different"}, {"exit": 1}, {"exit": False}, {"ok": 1},
    {"timed_out": True}, {"unverified": True}, {"empty_suite": True}, {"background": True},
    {"changed_during_run": True}, {"suite_issue": "conflict"}, {"truncated": True}, {"clipped": True},
])
def test_ambiguous_receipt_has_no_positive_evidence(cmd, report, kw):
    p = {"head": "h0", "made": []}
    record(p, cmd, report, **kw)
    assert not rules.current_test(p, "h0")
    assert not any(row.get("confirmed_summary") for row in p.get("check_evidence", {}).values())


@pytest.mark.parametrize("cmd,report", PAIRS)
@pytest.mark.parametrize("extra", [
    "Error: provider failed\n", "FAIL\n", "1 skipped\n", "[... 123 bytes omitted ...]\n",
    "Sortie tronquée\n", "§" * 8300 + "\n", "exit 1\n", "no tests ran\n", "BAD\r",
])
def test_masked_errors_or_truncations_cannot_confirm(cmd, report, extra):
    p = {"head": "h0", "made": []}
    record(p, cmd, extra + report)
    assert not rules.current_test(p, "h0")


@pytest.mark.parametrize("cmd,report", [
    ("jest", JEST.replace("Test Suites:", "  ✓ one (2 ms)\nTest Suites:")),
    ("node node_modules/fake-vite/vitest.mjs run", VITE),
    ("node node_modules/other/bin/jest.js --runInBand", JEST),
    ("jest", JEST.replace("2 total", "4 total")), ("jest", JEST + JEST),
    ("jest", JEST.replace("1 passed, 1 total", "3 passed, 3 total")),
    ("jest", JEST.replace("0 total", "1 failed, 1 total")), ("jest", VITE),
    ("jest", "Tests: 2 passed, 2 total"), ("vitest run", JEST),
    ("vitest run", VITE.replace("2 passed (2)", "2 passed (4)")),
    ("vitest run", VITE.replace("2 tests", "1 test")), ("vitest run", VITE + "Errors 1 error"),
    ("go test", "ok\texample\t0.001s"), ("go test -v", GO.replace("0.002s", "(cached)")),
    ("go test -v", GO.replace("PASS: TestAdd", "PASS: TestWrong")), ("go test -v", GO + GO),
    ("go test -v", GO + "?\tpkg [no test files]"), ("go test -v", GO.replace("PASS\n", "")),
    ("cargo test", DOC), ("cargo test", RUST.replace("0 ignored", "1 ignored")),
    ("cargo test", RUST.replace("1 passed", "2 passed")), ("cargo test", RUST + "running 2 tests"),
    ("cargo test", RUST.replace("test tests::add ... ok", "")),
    ("cargo test", RUST.replace("0 failed", "1 failed")), ("cargo test", RUST.replace("finished in 0.00s", "")),
    ("jest --listTests", JEST), ("vitest list", VITE), ("vitest --watch", VITE),
    ("cargo test --no-run", RUST), ("go test -v -list Foo", GO), ("go test -v -run Missing", GO),
    ("npm test", JEST), ("jest || true", JEST), ("cd app && cargo test", RUST),
    ("env CI=1 vitest run", VITE), ("jest | cat", JEST), ("go test -v; true", GO),
])
def test_bad_reports_and_discovery(cmd, report):
    p = {"head": "h0", "made": []}
    record(p, cmd, report)
    assert not rules.current_test(p, "h0")


def test_go_failure_remains_pending_after_another_green_suite():
    p = {"head": "r", "made": []}
    record(p, "cargo test", RUST)
    for reason in ["FAIL", "FAIL\tapp 0.02s", "--- FAIL: TestAdd (0.00s)", "app [build failed]"]:
        assert record(p, "go test -v", reason)["suite_issue"] == "conflict"
        assert not rules.current_test(p, "r")
    record(p, "go test -v", GO)
    assert rules.current_test(p, "r")
