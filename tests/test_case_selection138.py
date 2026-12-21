"""A successful launcher, discovery and a passing test are three different things."""

import json
import shutil
import subprocess

import pytest

from birds import standalone
from birds.canvas import work
from birds.canvas import work_evidence as evidence

NODE = "node --test --test-name-pattern=missing"
SPEC = "✔ test/secret.test.js (55.33ms)\nℹ tests 1\nℹ pass 1\nℹ fail 0"
TAP = "1..0\n# Subtest: test/secret.test.js\nok 1 - test/secret.test.js\n1..1\n# tests 1\n# pass 1\n# fail 0"
COLLECT = "2 tests collected in 0.01s"


def record(state, cmd, report, code=0, **flags):
    args = {"command": cmd}
    receipt = dict(
        args, head=state["head"], exit=code, ok=code == 0, complete=True, **flags
    )
    state["last_run"] = receipt
    evidence.observe(state, args, receipt, report)
    return receipt


@pytest.mark.parametrize(
    "cmd,report,reason",
    [
        ("python3 -m pytest -q", COLLECT, "collection"),
        ("env MODE=x pytest", "=== 1 test collected in 0.00s ===", "collection"),
        ("pytest -k ok", "1/2 tests collected (1 deselected) in 0.01s", "collection"),
        (
            "pytest -v",
            "1 passed in 0.20s\n\033[32m== 5 tests collected in 1.01s ==\033[0m\r\n",
            "collection",
        ),
        (NODE, SPEC, "selection"),
        (
            NODE,
            SPEC.replace("test/secret.test.js", "earlier") + "\n" + SPEC,
            "selection",
        ),
        (NODE, TAP.replace("test/secret.test.js", "earlier") + "\n" + TAP, "selection"),
        (NODE + " --test-reporter=tap", TAP, "selection"),
        ("node --test --test-name-pattern missing", SPEC, "selection"),
        ("node --test --test-only", SPEC.replace(".js", ".mjs"), "selection"),
        ("node --test --test-skip-pattern=.*", TAP.replace(".js", ".cjs"), "selection"),
        (
            "node --test --test-only",
            "✔ dir/a b.ts (44ms)\n✔ dir/b.js (5ms)\nℹ tests 2\nℹ pass 2\nℹ fail 0",
            "selection",
        ),
        ("npm test", "> node --test --test-only\n" + SPEC, "selection"),
    ],
)
def test_inconclusive_does_not_clear_failure_or_enable_retry(cmd, report, reason):
    state = {"head": "before"}
    record(state, cmd, "red", 1)
    state["head"] = "after"
    r = record(state, cmd, report)
    assert (r["exit"], r["ok"]) == (0, True)
    assert evidence.command_issue(cmd, report) == r.get("suite_issue") == reason
    assert not evidence.current_test(state, "after")
    assert not evidence.replayable(r)
    assert evidence.retry(state, "later", subdirectories=True) is None
    assert "secret" not in json.dumps(state)
    for lang in ("en", "fr"):
        loop = work.Loop(
            None, {}, work.WorkPolicy(), lang=lang, project=state, head=lambda: "after"
        )
        notice = evidence.suite_notice(r, lang)
        assert notice and notice in work.check_line(state, lang)
        assert notice in loop._state_lines({}, lang)
    state = json.loads(json.dumps(state))
    record(state, "pytest other.py", "1 passed in 0.01s")
    assert len(evidence.pending(state, "after")) == 1
    assert not evidence.current_test(state, "after")
    assert reason == evidence.pending(state, "after")[0]["status"]


@pytest.mark.parametrize(
    "cmd,report",
    [
        ("node --test", SPEC),
        ("node --test sample.js", TAP),
        (NODE, SPEC.replace("test/secret.test.js", "a real check")),
        (NODE, TAP.replace("test/secret.test.js", "a real check")),
        (
            NODE,
            "✔ a genuine case (1ms)\n✔ module.js (3ms)\nℹ tests 2\nℹ pass 2\nℹ fail 0",
        ),
        ("pytest", "collected 1 item\n1 passed in 0.01s"),
        ("pytest", COLLECT + "\n== 1 passed in 0.01s =="),
        ("pytest", "a label: 4 tests collected in 0.02s\n1 passed"),
    ],
)
def test_genuine_results_survive(cmd, report):
    state = {"head": "now"}
    assert not evidence.command_issue(cmd, report)
    r = record(state, cmd, report)
    assert not r.get("suite_issue")
    assert evidence.current_test(state, "now")


@pytest.mark.parametrize(
    "flags", [{"timed_out": True}, {"clipped": True}, {"capture_incomplete": True}]
)
def test_no_inference_from_partial_result(flags):
    state = {"head": "now"}
    assert not record(state, NODE, SPEC, **flags).get("suite_issue")
    assert evidence.pending(state, "now")[0]["status"] == "unknown"


def test_failure_wins_over_file_placeholder():
    state = {"head": "now"}
    assert (
        record(state, NODE, SPEC.replace("fail 0", "fail 1"))["suite_issue"]
        == "conflict"
    )
    assert not record(state, NODE, SPEC, 1).get("suite_issue")
    assert evidence.pending(state, "now")[0]["status"] == "failed"


def test_real_pytest_config_cannot_hide_red_case(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    path = tmp_path / "test_sample.py"
    path.write_text("def test_bad(): assert False\ndef test_good(): assert True\n")
    p = standalone.Project([], [])
    cmd = "python -m pytest -q -p no:cacheprovider"

    def run(command):
        args = {"command": command}
        report = p.execute("project_run", args)
        r = p.state["last_run"]
        evidence.observe(p.state, args, r, report)
        return r

    assert run(cmd)["exit"] == 1
    p.execute(
        "project_write",
        {"path": "pytest.ini", "content": "[pytest]\naddopts = --collect-only\n"},
    )
    receipt = run(cmd)
    assert receipt["exit"] == 0 and receipt.get("suite_issue") == "collection"
    assert run(cmd + " -o addopts= test_sample.py::test_good")["exit"] == 0
    assert p.final_checks() and not evidence.current_test(p.state, p.state["head"])
    p.execute("project_write", {"path": "pytest.ini", "content": "[pytest]\n"})
    p.execute(
        "project_write",
        {"path": path.name, "content": path.read_text().replace("False", "True")},
    )
    assert run(cmd)["exit"] == 0
    (stale,) = evidence.pending(p.state, p.state["head"])
    assert stale["head"] != p.state["head"]
    run(cmd + " -o addopts= test_sample.py::test_good")
    assert evidence.current_test(p.state, p.state["head"])


@pytest.mark.parametrize("reporter", ["spec", "tap"])
def test_live_node_selection(tmp_path, reporter):
    if not shutil.which("node"):
        pytest.skip("Node unavailable")
    if (
        int(
            subprocess.check_output(
                ["node", "-p", "process.versions.node.split('.')[0]"]
            )
        )
        < 22
    ):
        pytest.skip("Node 22+ selection behavior")
    (tmp_path / "test.js").write_text(
        "const test = require('node:test'); test('red', () => {throw Error('red')}); test('green', () => {});"
    )
    state = {"head": "now"}
    for name in ("missing", "green", "red"):
        cmd = f"node --test --test-reporter={reporter} --test-name-pattern={name}"
        result = subprocess.run(
            cmd.split(),
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        assert result.returncode == int(name == "red")
        receipt = record(state, cmd, result.stdout, result.returncode)
        row = list(state["check_evidence"].values())[-1]
        if name == "missing":
            assert (
                receipt.get("suite_issue") in ("selection", "skipped")
                or row["status"] == "empty"
            )
        assert bool(row.get("confirmed_summary")) == (name == "green")


@pytest.mark.parametrize(
    "cmd,report,code,proof",
    [
        ("pytest", "1 failed in 0.2s", 1, "1 passed in 0.3s"),
        ("pytest", COLLECT, 0, "1 passed in 0.3s"),
        (
            "pytest -qq",
            "exit 0\nfile.py: 1\ntest_sample.py: 2\n\n",
            0,
            "3 passed in 0.3s",
        ),
        (NODE, SPEC, 0, SPEC.replace("test/secret.test.js", "missing")),
    ],
)
def test_silent_retry_does_not_discharge_prior_evidence(cmd, report, code, proof):
    state = {"head": "now"}
    record(state, cmd, report, code)
    assert evidence.pending(state, "now")
    record(state, cmd, proof, timed_out=True)
    state = json.loads(json.dumps(state))
    silent = record(state, cmd, "exit 0\n")
    assert silent.get("suite_issue") == "unproven"
    assert not evidence.replayable(silent)
    record(state, "pytest other.py", "1 passed")
    assert not evidence.current_test(state, "now")
    record(state, cmd, proof)
    assert evidence.current_test(state, "now")
    assert all("needs_summary" not in r for r in state["check_evidence"].values())


@pytest.mark.parametrize(
    "flag",
    [
        "empty_suite",
        "checked_tail",
        "clipped",
        "capture_incomplete",
        "truncated",
        "omitted",
    ],
)
def test_refresh_does_not_call_incomplete_output_a_pass(flag):
    state = {"head": "now"}
    record(state, "pytest", "1 passed", **{flag: True})
    loop = work.Loop(
        None, {}, work.WorkPolicy(), lang="en", project=state, head=lambda: "now"
    )
    line = loop._state_lines({}, "en")
    assert "passes" not in line
    assert ("no tests run" if flag == "empty_suite" else "partial output") in line


@pytest.mark.parametrize(
    "report",
    [
        "# tests 1\n# pass 1\n# fail 0",
        "ok 1 - a real case # SKIP\n" + TAP,
        "✔ real (1ms)\n" + "." * 8400 + "\nℹ tests 250\nℹ pass 250\nℹ fail 0",
    ],
)
def test_filtered_totals_do_not_identify_a_case(report):
    state = {"head": "now"}
    receipt = record(state, NODE, report)
    assert receipt.get("suite_issue") in ("selection", "unproven")
    assert not evidence.current_test(state, "now")


def test_missing_status_is_not_a_process_success():
    state = {
        "head": "now",
        "last_run": {"command": "pytest", "ok": True, "head": "now"},
    }
    loop = work.Loop(
        None, {}, work.WorkPolicy(), lang="en", project=state, head=lambda: "now"
    )
    assert "status unavailable" in loop._state_lines({}, "en")
