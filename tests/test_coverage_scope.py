from copy import deepcopy
import pytest

from birds.canvas import work_evidence as ev

CHECKS = [
    ("python3 -m unittest -q test_price.Postage.test_threshold", "python3 -m unittest -q test_price"),
    ("python -m unittest tests.test_fee.X.test_a", "python -m unittest tests.test_fee"),
    ("pytest -q tests/test_fee.py::TestFee::test_cash", "pytest -q tests/test_fee.py"),
    ("python3 -m pytest fee_test.py::test_tax", "python3 -m pytest fee_test.py"),
]


def evidence(cmd):
    project = {"head": "h1", "made": ["h1"]}
    last = project["last_run"] = dict(command=cmd, ok=True, complete=True, exit=0, head="h1")
    ev.observe(project, {"command": cmd}, last, "1 passed in 0.03s" if "pytest" in cmd else
               "Ran 1 test in 0.001s\n\nOK\n")
    return project


@pytest.mark.parametrize("cmd,scope", CHECKS)
def test_enclosing_suite_is_explicit_and_read_only(cmd, scope):
    project = evidence(cmd)
    saved = deepcopy(project)
    args = {"command": scope}
    assert ev.focused_scope(project, "h1") == scope
    assert ev.requested_coverage(project, args, "h1")
    assert not ev.requested_coverage(project, args, "h2")
    assert not ev.requested_coverage(project, dict(args, directory="other"), "h1")
    assert not ev.requested_coverage(project, dict(args, background=True), "h1")
    assert not ev.requested_coverage(project, {"command": cmd}, "h1")
    assert not ev.replayable(project["last_run"])
    assert saved == project
    for other in (scope + "\n", scope + " && true", "pytest", "python3 -m unittest",
                  scope + ".py", "python3 -m unittest -q test_other", None, 3, ""):
        assert not ev.requested_coverage(project, {"command": other}, "h1")
    for code in (0, 1):
        p = deepcopy(project)
        receipt = dict(p["last_run"], exit=code, ok=not code, command=scope)
        ev.observe(p, args, receipt, "1 passed" if not code else "1 failed")
        assert not ev.requested_coverage(p, args, "h1")
        if code:
            assert ev.pending(p, "h1")
            assert not ev.current_test(p, "h1")


@pytest.mark.parametrize("changed", ["unverified", "timed_out", "background", "changed_during_run",
                                     "empty_suite", "suite_issue", "directory", "command", "exit"])
def test_uncertain_receipt(changed):
    p = evidence(CHECKS[0][0])
    p["last_run"][changed] = True
    assert not ev.focused_scope(p, "h1")


@pytest.mark.parametrize("change", [dict(made=[]), dict(made=["h0"]), dict(head="h0"),
                                    dict(check_overflow=True), dict(script_diagnostic=True)])
def test_stale(change):
    assert not ev.focused_scope({**evidence(CHECKS[0][0]), **change}, "h1")


@pytest.mark.parametrize("change", [dict(confirmed_summary=False), dict(status="unknown"), dict(no_replay=True),
                                     dict(head="h0"), dict(status="failed")])
def test_missing_proof(change):
    p = evidence(CHECKS[0][0])
    next(iter(p["check_evidence"].values())).update(change)
    assert not ev.focused_scope(p, "h1")


@pytest.mark.parametrize("cmd", ["pytest -q ../test_file.py::test_x", "python3 -m unittest test_mod",
                                 "python -m unittest test_mod.Foo.test_y && true",
                                 "pytest -q test_file.py::test_x -p plugin",
                                 "pytest -q /tmp/test_file.py::test_y", "pytest -q test_file.py::test_y[2]",
                                 "python3 -m unittest -q test_mod.A.test_y\n",
                                 "python3 -m unittest -q test_mod.A.test_y ; true"])
def test_no_ambiguous_scope(cmd):
    assert not ev.focused_scope(evidence(cmd), "h1")
