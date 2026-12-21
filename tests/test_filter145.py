"""A real failed selection cannot be cleared by silently filtering its tests."""

import json
import shutil
import subprocess

import pytest

from birds import standalone
from birds.canvas import work_evidence as rules


def observe(project, report, code=0, cmd="pytest -q", **flags):
    args = {"command": cmd}
    last = dict(args, head=project["head"], exit=code, complete=True, ok=not code)
    last.update(flags)
    project["last_run"] = last
    rules.observe(project, args, last, report, long_repository=True)
    return last


@pytest.mark.parametrize("metadata", [False, True])
@pytest.mark.parametrize(
    "filtered",
    [
        "1 passed, 1 deselected",
        "1 passed, 1 skipped",
        "1 passed, 1 xfailed",
        "1 passed",
        "2 passed, 1 deselected",
        "2 passed\ninterrupted",
    ],
)
def test_initial_failure_survives_incomplete_or_filtered_retry(metadata, filtered):
    p = {"head": "current", "made": ["current"]}
    if metadata:
        for i in range(rules.MAX_CHECKS):
            observe(p, "1 passed", cmd=f"pytest test_{i}.py")
    observe(p, "1 failed, 1 passed in 0.02s", 1)
    assert "Check #1" in rules.summary(p, "current", "en")
    for flags in ({"omitted": True}, {"complete": False}, {"truncated": True}):
        observe(p, "2 passed", **flags)
        assert not rules.current_test(p, "current")
    p = json.loads(json.dumps(p))
    receipt = observe(p, filtered)
    assert receipt["suite_issue"] == "coverage"
    assert not rules.replayable(receipt)
    assert not rules.current_test(p, "current")
    assert "confirmed_summary" not in rules.pending(p, "current")[0]
    observe(p, "2 passed in 0.02s")
    assert rules.current_test(p, "current")


def test_same_deliberate_selection_can_recover():
    p = {"head": "a"}
    cmd = "pytest -q -k focus"
    observe(p, "1 failed, 1 passed, 4 deselected in 0.01s", 1, cmd)
    observe(p, "1 passed, 5 deselected in 0.01s", 0, cmd)
    assert not rules.current_test(p, "a")
    observe(p, "2 passed, 4 deselected in 0.01s", 0, cmd)
    assert rules.current_test(p, "a")


def test_real_pytest_filter_after_failure(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    (tmp_path / "test_demo.py").write_text(
        "def test_green(): pass\ndef test_red(): assert False\n"
    )
    project = standalone.Project([], [])
    args = {"command": "python3 -m pytest -q -p no:cacheprovider"}

    def run():
        shown = project.execute("project_run", args)
        rules.observe(
            project.state, args, project.state["last_run"], shown, long_repository=True
        )
        return shown

    assert "1 failed, 1 passed" in run()
    project.execute(
        "project_write",
        {"path": "pytest.ini", "content": "[pytest]\naddopts = -k green\n"},
    )
    assert "1 passed, 1 deselected" in run()
    assert "coverage" in project.final_checks()
    project.execute("project_write", {"path": "pytest.ini", "content": "[pytest]\n"})
    assert "1 failed, 1 passed" in run()


@pytest.mark.parametrize(
    "flag",
    [
        "--test_name_pattern=missing",
        "--test_only",
        "--test_skip_pattern=red",
        "--test-name_pattern=missing",
        "--test_name-pattern=missing",
    ],
)
def test_node_underscore_aliases(tmp_path, flag):
    if (
        not shutil.which("node")
        or int(
            subprocess.check_output(
                ["node", "-p", "process.versions.node.split('.')[0]"], timeout=10
            )
        )
        < 22
    ):
        pytest.skip("Node 22+ selection behavior")
    (tmp_path / "test.js").write_text(
        "require('node:test')('red', () => { throw Error('red') });"
    )
    cmd = f"node --test {flag}"
    result = subprocess.run(
        cmd.split(),
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    p = {"head": "a"}
    observe(p, result.stdout, cmd=cmd)
    assert not rules.current_test(p, "a")
    assert rules.pending(p, "a")[0]["status"] in (
        "selection",
        "skipped",
        "empty",
        "unproven",
    )
    observe(p, "✔ selected (1ms)\nℹ tests 1\nℹ pass 1\nℹ fail 0", cmd=cmd)
    assert rules.current_test(p, "a")
