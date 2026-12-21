"""A shorter green run must not erase the first failed unittest or Node suite."""

import json
import shutil

import pytest

from birds import standalone
from birds.canvas import work_evidence as evidence

UNIT = "python3 -m unittest -q"
NODE = "node --test"
FAIL = "Ran 2 tests in 0.003s\n\nFAILED (failures=1)"
ONE = "Ran 1 test in 0.001s\n\nOK"
TWO = "Ran 2 tests in 0.001s\n\nOK"


def node(n, failed=0, prefix="#"):
    return "\n".join(
        f"{prefix} {line}"
        for line in (
            f"tests {n}",
            "suites 0",
            f"pass {n - failed}",
            f"fail {failed}",
            "cancelled 0",
            "skipped 0",
            "todo 0",
            "duration_ms 2.00",
        )
    )


def observe(p, cmd, output, code=0, directory="", **flags):
    args = {"command": cmd, "directory": directory}
    p["last_run"] = r = dict(
        args, exit=code, complete=True, ok=not code, head=p["head"]
    )
    r.update(flags)
    evidence.observe(p, args, r, output, long_repository=True)
    return r


@pytest.mark.parametrize(
    "cmd,red,short,green",
    [
        (UNIT, FAIL, ONE, TWO),
        ("python -m unittest discover", FAIL.replace("\n", "\r\n"), ONE, TWO),
        (NODE, node(2, 1), node(1), node(2)),
        (
            NODE,
            node(2, 1, "ℹ") + "\n\n✖ failing tests:\nprivate",
            node(1, prefix="ℹ"),
            node(2, prefix="ℹ"),
        ),
    ],
)
def test_failure_count_survives_a_lost_result_and_reload(cmd, red, short, green):
    p = {"head": "before"}
    observe(p, cmd, red, code=1)
    p.update(head="after", made=["after"])
    observe(p, cmd, green, complete=False)
    p = json.loads(json.dumps(p))
    assert "private" not in str(p)
    r = observe(p, cmd, short)
    assert r["exit"] == 0 and r["ok"] and r.get("suite_issue") == "coverage"
    assert not evidence.replayable(r)
    assert "couverture" in evidence.summary(p, "after", "fr")
    assert "coverage" in evidence.summary(p, "after", "en")
    assert "1, minimum antérieur 2" in evidence.summary(p, "after", "fr")
    assert "1, previous minimum 2" in evidence.summary(p, "after", "en")
    observe(p, cmd, green, directory="other")
    assert not evidence.current_test(p, "after")
    assert len(evidence.pending(p, "after")) == 1
    assert evidence.retry(p, "after", subdirectories=True) is None
    observe(p, cmd, green)
    assert evidence.current_test(p, "after")
    assert all("required_passes" not in v for v in p["check_evidence"].values())


@pytest.mark.parametrize(
    "cmd,red",
    [
        (UNIT, FAIL),
        (NODE, node(2, 1)),
    ],
)
@pytest.mark.parametrize(
    "flag",
    [
        "timed_out",
        "capture_incomplete",
        "clipped",
        "omitted",
        "truncated",
        "changed_during_run",
        "checked_tail",
        "unverified",
        "empty_suite",
    ],
)
def test_inconclusive_run_does_not_invent_a_minimum(cmd, red, flag):
    p = {"head": "before"}
    observe(p, cmd, red, code=1, **{flag: True})
    assert all("required_passes" not in v for v in p["check_evidence"].values())


@pytest.mark.parametrize(
    "cmd,red",
    [
        (NODE, node(2, 1).replace("pass 1", "pass 3")),
        (NODE, node(2, 1).replace("skipped 0", "skipped 1")),
        (NODE, node(2, 1).replace("todo 0", "todo 1")),
        (NODE, node(2, 1).replace("cancelled 0", "cancelled 1")),
        (NODE, node(2, 1).replace("# skipped 0\n", "")),
        (NODE, node(2, 1) + "\n" + node(2, 1)),
        (NODE, node(2)),
        (UNIT, FAIL.replace("failures=1", "errors=1")),
        (UNIT, FAIL.replace("failures=1", "failures=1, skipped=1")),
        (UNIT, FAIL + "\nother"),
        (UNIT, FAIL + "\n" + FAIL),
        (UNIT + " || true", FAIL),
        ("env MODE=dev " + UNIT, FAIL),
        ("pytest -q", FAIL),
    ],
)
def test_ambiguous_error_cannot_impose_a_minimum(cmd, red):
    p = {"head": "before"}
    observe(p, cmd, red, code=1)
    assert all("required_passes" not in v for v in p["check_evidence"].values())


@pytest.mark.parametrize("cmd", [UNIT, NODE])
def test_real_worker_lost_discovery_then_repair(tmp_path, monkeypatch, cmd):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    if cmd == UNIT:
        filename = "test_cases.py"
        keep = "import unittest\nclass Checks(unittest.TestCase):\n    def test_keep(self): pass\n"
        failing = "    def test_target(self): self.assertEqual(2, 3)\n"
        fixed = failing.replace("2, 3", "3, 3")
    else:
        if not shutil.which("node"):
            pytest.skip("Node unavailable")
        filename = "cases.test.js"
        keep = "const test=require('node:test');\ntest('keep',()=>{});\n"
        failing = "test('target',()=>{if(2!==3)throw Error('target')});\n"
        fixed = failing.replace("2!==3", "3!==3")
    (tmp_path / filename).write_text(keep + failing)
    project = standalone.Project([], [])
    args = {"command": cmd}

    def check():
        report = project.execute("project_run", args)
        receipt = project.state["last_run"]
        evidence.observe(project.state, args, receipt, report, long_repository=True)
        return receipt

    assert check()["exit"] == 1
    project.execute("project_write", {"path": filename, "content": keep})
    assert check()["exit"] == 0
    assert not evidence.current_test(project.state, project.state["head"])
    assert "coverage" in project.final_checks()
    project.execute("project_write", {"path": filename, "content": keep + fixed})
    assert check()["exit"] == 0
    assert evidence.current_test(project.state, project.state["head"])
    assert not project.final_checks()


@pytest.mark.parametrize(
    "cmd,red,smaller,short,green",
    [
        (UNIT, FAIL, FAIL.replace("2 tests", "1 test"), ONE, TWO),
        (NODE, node(2, 1), node(1, 1), node(1), node(2)),
    ],
)
def test_smaller_failure_and_silent_retry_do_not_relax_the_original_bound(
    cmd, red, smaller, short, green
):
    p = {"head": "before"}
    observe(p, cmd, red, code=1)
    p.update(head="after", made=["after"])
    observe(p, cmd, smaller, code=1)
    observe(p, cmd, "exit 0")
    assert not evidence.current_test(p, "after")
    assert "Confirmed passes" not in evidence.summary(p, "after", "en")
    assert observe(p, cmd, short)["suite_issue"] == "coverage"
    assert "previous minimum 2" in evidence.summary(p, "after", "en")
    observe(p, cmd, green)
    assert evidence.current_test(p, "after")
