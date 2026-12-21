"""Duration jitter must not create artificial progress for one quiet unittest module."""

import hashlib
import json
import re
import runpy
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules

SUMMARY = "exit 0\n" + "-" * 70 + "\nRan 1 test in 0.001s\n\nOK\n"
CMD = "python3 -m unittest -q test_widget.py"


def project(cmd=CMD):
    head = "b" * 20
    key = hashlib.sha256(json.dumps(["", cmd]).encode()).hexdigest()[:32]
    row = {
        "head": head,
        "command": cmd,
        "directory": "",
        "confirmed_summary": True,
        "status": "ok",
    }
    last = {"head": head, "command": cmd, "ok": True, "complete": True, "exit": 0}
    return {
        "head": head,
        "last_run": last,
        "check_evidence": {key: row},
        "made": [head],
    }


def token(p, text=SUMMARY, command=CMD):
    return rules.unit_repeat_key(p, p["head"], {"command": command}, text)


def test_same_pass_different_clock():
    p = project()
    assert token(p) and token(p) == token(p, SUMMARY.replace("0.001", "0.205"))
    assert token(p) != token(p, SUMMARY.replace("1 test", "3 tests"))
    assert token(p) != token(p, SUMMARY.replace("1 test", "0 tests"))
    assert p == project()


@pytest.mark.parametrize(
    "text",
    [
        "",
        "timing\n" + SUMMARY,
        SUMMARY + "more",
        SUMMARY.replace("OK", "FAIL"),
        SUMMARY.replace("exit 0", "exit 1"),
        SUMMARY + SUMMARY,
        SUMMARY.replace("OK", "OK (skipped=1)"),
    ],
)
def test_only_the_bare_footer(text):
    assert token(project(), text) is None


@pytest.mark.parametrize(
    "flag",
    [
        "background",
        "truncated",
        "timed_out",
        "unverified",
        "omitted",
        "changed_during_run",
        "clipped",
    ],
)
def test_uncertain_results_keep_the_original_digest(flag):
    p = project()
    p["last_run"][flag] = True
    assert token(p) is None


@pytest.mark.parametrize(
    "cmd",
    [
        "python3 -m unittest",
        CMD + " | tail",
        "pytest test_unittest.py",
        "cat log",
        "time " + CMD,
    ],
)
def test_unsupported_commands_keep_the_original_digest(cmd):
    assert token(project(cmd), command=cmd) is None


def test_new_revision_requires_fresh_evidence():
    p = project()
    p["head"] = "f" * 20
    assert token(p) is None


def test_real_cli_with_synthetic_clock_variation(monkeypatch):
    execute = cli.Project.execute
    seen = []

    def advance(self, name, args):
        value = execute(self, name, args)
        if name == "project_run" and " -m unittest " in args["command"]:
            seen.append(args["command"])
            return re.sub(
                r"Ran 1 test in [\d.]+s", f"Ran 1 test in 0.{len(seen):03}s", value
            )
        return value

    monkeypatch.setattr(cli.Project, "execute", advance)
    env = runpy.run_path(str(Path(__file__).with_name("test_module_progress133.py")))
    result = env["simulate"]("identical")
    assert len(seen) == 2 and result["runs_refused"] > 0
    assert result["tracked_checks"] == 1 and result["test_scope_progress"] == 0
