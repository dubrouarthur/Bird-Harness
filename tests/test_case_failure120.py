"""Different failures in adjacent test runs must not collapse into the same retry."""

import base64
import zlib

import pytest

from birds import standalone as runner
from birds.canvas import work, work_evidence

ARGS = {"command": "go test -v ./..."}
TAIL = "repeated footer\n" * 550 + "FAIL\tmy/repo\t0.4s\nFAIL\n"


def invoke(monkeypatch, results):
    staged = iter(results)
    monkeypatch.setattr(runner.Project, "rpc", lambda self, name, args: {"head": "A", **(
        next(staged) if name == "project_run" else {})})
    project = runner.Project([], [])
    counts = {}
    seen = []
    for _ in results:
        project.execute("project_run", ARGS)
        receipt = project.state["last_run"]
        seen.append(work.command_failure_count(counts, receipt, ARGS))
    return seen, project


@pytest.mark.parametrize("archive", [None, "page_capture", "page_archive"])
def test_changing_go_failures_are_progress_even_when_footer_and_preview_match(monkeypatch, archive):
    rows = []
    for i, case in enumerate(("TestAdd/A", "TestAdd/a", "TestAdd/B", "TestAdd/A", "TestAdd/A")):
        failure = f"    \x1b[31m--- FAIL: {case} (0.{i}1s)\x1b[0m\r\n"
        row = dict(exit=1, timed_out=False, output=TAIL if archive else failure + TAIL)
        if archive:
            log = "unrelated\n" * (15000 if archive == "page_archive" else 7900) + failure + TAIL
            row[archive] = log if archive == "page_capture" else base64.b64encode(zlib.compress(log.encode())).decode()
        rows.append(row)
    counts, project = invoke(monkeypatch, rows)
    assert counts == [1, 1, 1, 2, 3]
    assert "TestAdd" not in str(project.state["last_run"])
    assert "TestAdd" not in str(project.state["last_run"]["failed_checks"])


def test_no_trust_in_worker_supplied_failure_digest(monkeypatch):
    rows = [dict(exit=1, timed_out=False, output=TAIL, failed_checks=str(i), page_archive="!") for i in range(3)]
    counts, project = invoke(monkeypatch, rows)
    assert counts == [1, 2, 3] and project.state["last_run"]["failed_checks"] == work.failed_checks(TAIL, "")


def test_truncated_output_is_not_green_from_a_footer_alone(monkeypatch):
    row = dict(exit=0, timed_out=False, output="=== RUN   TestX\n--- PASS: TestX (0.01s)\nPASS\nok  my/repo 0.1s\n",
               omitted=True)
    _, project = invoke(monkeypatch, [row])
    last = project.state["last_run"]
    work_evidence.observe(project.state, ARGS, last, row["output"], long_repository=True)
    assert last["omitted"] and next(iter(project.state["check_evidence"].values()))["status"] == "unknown"


def test_invalid_go_lines_and_case_durations():
    assert not work.failed_checks("--- FAIL: TestSomething is described here", "")
    assert not work.failed_checks("expected --- FAIL: TestSomething (1.1s)", "")
    assert work.failed_checks("--- FAIL: TestX (0.01s)", "") == work.failed_checks("", "--- FAIL: TestX (2.18s)")
    assert work.failed_checks("--- FAIL: TestX (0.01s)", "") != work.failed_checks("--- FAIL: TestY (0.01s)", "")
