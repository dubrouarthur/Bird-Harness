"""Different passing modules can have indistinguishable test summaries."""

import json
import os
import subprocess
import sys
import tempfile
from contextlib import chdir
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules


def simulate(kind, count=12, *, trailing=False):
    with tempfile.TemporaryDirectory() as root:
        base = Path(root).resolve()
        (base / "repo").mkdir()
        with chdir(base / "repo"):
            return run(base, kind, count, trailing=trailing)


def run(base, kind, count, *, trailing=False):
    env = {
        "PATH": f"{Path(sys.executable).parent}:{os.defpath}",
        "LANG": "C.UTF-8",
        "HOME": str(base),
    }

    def git(*args):
        return subprocess.check_output(
            ["git", *args], env=env, text=True, timeout=10
        ).strip()

    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("value = 1\n")
    for i in range(count):
        expect = 3 if kind == "regression" and i == count - 1 else i + 2
        Path(f"test_case{i}.py").write_text(
            "import unittest, calc\nclass Test(unittest.TestCase):\n"
            f"    def test_value(self): self.assertEqual(calc.value + {i}, {expect})\n"
        )
    git("add", "--", ".")
    git(
        "-c",
        "user.name=Sample",
        "-c",
        "user.email=user@example.invalid",
        "commit",
        "-qm",
        "Start",
    )
    before = git("rev-parse", "HEAD")

    def command(cmd):
        return ("project_run", {"command": cmd})

    plan = [
        command("git switch -c update"),
        (
            "project_edit",
            {"path": "calc.py", "edits": [{"old": "value = 1", "new": "value = 2"}]},
        ),
    ]
    for i in range(count):
        fn = "test_case0" if kind == "identical" else f"test_case{i}"
        selection = f"{fn}.py -q" if trailing else f"-q {fn}.py"
        plan.append(command(f"python3 -m unittest {selection}"))
    plan += [command("git status --short"), command("git diff --stat")]
    requests = []

    def send(data, timeout):
        requests.append(data)
        assert len(requests) < len(plan) + 8
        if len(requests) > len(plan):
            return {
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": "Review requested."},
                    }
                ]
            }
        name, args = plan[len(requests) - 1]
        call = {
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)},
        }
        return {
            "choices": [
                {"finish_reason": "tool_calls", "message": {"tool_calls": [call]}}
            ]
        }

    result = cli.session(
        "Fix calc on a new branch from main, run unittest and commit your changes.",
        model="fixture",
        effort="high",
        transport=send,
        prefix=["env", "-i", *(f"{k}={v}" for k, v in env.items())],
        trajectory=base / "trace.json",
        context_window=1048576,
        max_output_tokens=393216,
        external_limits=True,
    )
    stats = result["work_counters"]
    assert git("rev-parse", "HEAD") == before
    return {
        k: stats.get(k, 0)
        for k in (
            "runs",
            "runs_refused",
            "tracked_checks",
            "failed_here",
            "open_checks",
            "test_scope_progress",
        )
    } | {"stop": result["stop"], "calls": len(requests)}


if __name__ == "__main__":
    for kind in ("different", "regression", "identical"):
        print(kind, simulate(kind), flush=True)


@pytest.mark.parametrize("kind", ["different", "regression", "identical"])
@pytest.mark.parametrize("trailing", [False, True])
def test_real_modules(kind, trailing):
    stats = simulate(kind, trailing=trailing)
    if kind == "identical":
        assert stats["tracked_checks"] == 1
        assert stats["test_scope_progress"] == 0
        assert stats["runs_refused"] > 0
    else:
        assert stats["runs_refused"] == 0
        assert stats["tracked_checks"] == 12
        assert stats["failed_here"] == stats["open_checks"] == int(kind == "regression")
        assert 0 < stats["test_scope_progress"] <= 11


def observe(command, seen, *, row=None, receipt=None, state=None, args=None):
    import hashlib

    record = {
        "head": "vh",
        "status": "ok",
        "confirmed_summary": True,
        "directory": "",
        "command": command,
        **(row or {}),
    }
    key = hashlib.sha256(json.dumps(["", command]).encode()).hexdigest()[:32]
    last = {
        "head": "vh",
        "command": command,
        "ok": True,
        "exit": 0,
        "complete": True,
        **(receipt or {}),
    }
    project = {
        "head": "vh",
        "made": ["vh"],
        "last_run": last,
        "check_evidence": {key: record},
        **(state or {}),
    }
    return rules.fresh_test_module(
        project, "vh", {"command": command, **(args or {})}, seen
    )


def test_one_observation_per_module_and_capacity_per_run():
    seen = set()
    assert not observe("python3 -m unittest -q tests/test_a.py", seen)
    for alias in (
        "python -m pytest -v tests/test_a.py",
        "pytest tests/test_a.py",
        "unittest tests/test_a.py",
        "pytest tests/test_a.py -v",
        "python -m unittest tests/test_a.py -q",
    ):
        assert not observe(alias, seen)
    assert observe("node --test tests/new.spec.js", seen)
    for i in range(2, rules.MAX_CHECKS):
        assert observe(f"pytest -q tests/test_{i}.py", seen)
    assert not observe("pytest tests/test_overflow.py", seen)
    assert len(seen) == rules.MAX_CHECKS and all(
        type(k) is bytes and len(k) == 32 for k in seen
    )


@pytest.mark.parametrize(
    "cmd",
    [
        "pytest",
        "pytest -q",
        "pytest test_a.py test_b.py",
        "pytest test_b.py::test_new",
        "pytest test_b.py | head",
        "pytest ../test_b.py",
        "pytest /test_b.py",
        "pytest ./test_b.py",
        "pytest --ignore tests/test_b.py",
        "pytest -q tests/test_b.py -v",
        "pytest tests/test_b.py -v -v",
        "python -m unittest tests/test_b.py -f",
        "node --test app.spec.js -v",
        "pytest tests/test_b.py -q; true",
        "pytest test_b.py; true",
        "python3 -m unittest -q test_b",
        "node --test app.js",
        "python3 test_b.py",
        "pytest test_b.py\n",
        "pytest test_" + "a" * 510 + ".py",
    ],
)
def test_unrecognized_scope(cmd):
    seen = {b"known"}
    assert not observe(cmd, seen) and seen == {b"known"}


@pytest.mark.parametrize(
    "invalid",
    [
        *(
            {"row": {k: v}}
            for k, v in [
                ("head", "old"),
                ("status", "failed"),
                ("confirmed_summary", False),
                ("command", "pytest test_c.py"),
                ("directory", "sub"),
                ("no_replay", True),
            ]
        ),
        *(
            {"receipt": {k: True}}
            for k in (
                "timed_out",
                "capture_incomplete",
                "clipped",
                "empty_suite",
                "suite_issue",
                "changed_during_run",
                "unverified",
                "truncated",
                "omitted",
                "background",
                "error",
            )
        ),
        *(
            {"state": {k: True}}
            for k in (
                "save_uncertain",
                "save_error",
                "check_overflow",
                "script_diagnostic",
            )
        ),
        {"receipt": {"exit": 1}},
        {"receipt": {"directory": "other"}},
        {"receipt": {"complete": False}},
        {"state": {"made": []}},
        {"args": {"background": True}},
        {"args": {"directory": "."}},
    ],
)
def test_bad_proof_never_grants_progress(invalid):
    seen = {b"known"}
    assert not observe("pytest test_b.py", seen, **invalid) and seen == {b"known"}


@pytest.mark.parametrize("launcher", ["pytest", "python3 -m pytest", "python -m unittest"])
@pytest.mark.parametrize("option", ["-q", "-v"])
def test_single_trailing_option(launcher, option):
    seen = {b"known"}
    assert observe(f"{launcher} tests/test_c.py {option}", seen)
    assert not observe(f"{launcher} {option} tests/test_c.py", seen)
