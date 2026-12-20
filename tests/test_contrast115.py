"""Passing before and after is a prompt for coverage, never proof of a fix."""
import copy
import json

import pytest

from birds.canvas import work_evidence as ev


def go(n):
    return "".join(f"=== RUN   TestPrivate{i}\n--- PASS: TestPrivate{i} (0.01s)\n" for i in range(n)) + "PASS\nok\tprivate/pkg\t0.01s\n"


def rust(n):
    return (f"running {n} tests\n" + "".join(f"test private{i} ... ok\n" for i in range(n)) +
            f"test result: ok. {n} passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s\n")


def jest(n):
    return (f"Test Suites: 1 passed, 1 total\nTests: {n} passed, {n} total\n"
            "Snapshots: 0 total\nTime: 0.321 s\nRan all test suites.\n")


def vitest(n):
    return f"Test Files  1 passed (1)\nTests  {n} passed ({n})\nStart at  21:00:24\nDuration  8ms\n"


def npm(n):
    progress = "".join(f"✔ private{i} (1.2ms)\n" for i in range(n))
    return ("> test\n> node --test\n" + progress +
            f"ℹ tests {n}\nℹ suites 0\nℹ pass {n}\nℹ fail 0\nℹ cancelled 0\nℹ skipped 0\nℹ todo 0\nℹ duration_ms 12.34\n")


RUNS = [("go test -count=1 -v ./...", go), ("cargo test --offline", rust),
        ("jest --runInBand", jest), ("pnpm exec vitest run", vitest),
        ("node node_modules/jest/bin/jest.js", jest), ("npm test", npm)]


def observe(p, cmd, output, **kwargs):
    r = dict(head=p["head"], command=cmd, directory="", complete=True, ok=True, exit=0)
    r.update(kwargs)
    p["last_run"] = r
    ev.observe(p, {"command": cmd, "directory": r["directory"]}, r, output, long_repository=True)


def pair(cmd, old, new, **flags):
    p = {"head": "base"}
    observe(p, cmd, old)
    p.update(head="after", made=["after"])
    observe(p, cmd, new, **flags)
    return p


@pytest.mark.parametrize("cmd,report", RUNS)
def test_equal_total_asks_for_counterexample_only(cmd, report):
    p = pair(cmd, report(3), report(3))
    assert ev.current_test(p, "after")
    before = copy.deepcopy(p)
    mem = {}
    hint = ev.contrast_prompt(p, mem, "en")
    assert "already passed" in hint and "boundary" in hint
    assert "avant les modifications" in ev.contrast_prompt(p, {}, "fr")
    assert not ev.contrast_prompt(p, mem, "en")
    assert p == before and not ev.replayable(p["last_run"])
    assert "private" not in json.dumps(p).lower()
    assert not ev.contrast_note(pair(cmd, report(1), report(3)), "en")


@pytest.mark.parametrize("cmd,report", RUNS)
def test_discovery_drop(cmd, report):
    p = pair(cmd, report(4), report(2))
    assert "down from 4" in ev.contrast_note(p, "en")
    assert "contre 4" in ev.contrast_note(p, "fr")


def test_multi_package_and_empty_doctest():
    p = pair("cargo test", rust(1) + rust(2) + rust(0), rust(1) + rust(0))
    assert "down from 3" in ev.contrast_note(p, "en")
    p = pair("go test -v ./...", go(1) + go(3).replace("private/pkg", "private/alt"), go(2))
    assert "down from 4" in ev.contrast_note(p, "en")


@pytest.mark.parametrize("cmd,report", RUNS)
@pytest.mark.parametrize("flags", [{"capture_incomplete": True}, {"truncated": True}, {"directory": "other"},
                                   {"exit": 1, "ok": False}, {"changed_during_run": True}])
def test_never_compare_incomplete_or_different_scope(cmd, report, flags):
    assert not ev.contrast_note(pair(cmd, report(1), report(1), **flags), "en")


@pytest.mark.parametrize("cmd,report,bad", [
    ("go test -v", go, go(1).replace("0.01s\n", "(cached)\n")),
    ("cargo test", rust, rust(2).replace("0 ignored", "1 ignored")),
    ("vitest run", vitest, vitest(2).replace("2 passed (2)", "2 passed (3)")),
    ("jest", jest, jest(2) + jest(2)),
    ("npm test", npm, npm(2).replace("skipped 0", "skipped 2")),
])
def test_ambiguous_reports(cmd, report, bad):
    assert not ev.contrast_note(pair(cmd, report(2), bad), "en")
    assert not ev.contrast_note(pair(cmd + " | tail -10", report(2), report(2)), "en")
