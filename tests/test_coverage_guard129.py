"""After a failure, filtering it out of an unchanged command is not a repair."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules

PY = "python3 -m pytest -q -p no:cacheprovider"


def observe(project, report, *, cmd=PY, cwd="", code=0, **flags):
    args = {"directory": cwd, "command": cmd}
    receipt = {
        **args,
        "head": project["head"],
        "complete": True,
        "ok": code == 0,
        "exit": code,
        **flags,
    }
    project["last_run"] = receipt
    rules.observe(project, args, receipt, report)
    return receipt


def regressed(cmd=PY, before="2 passed in 0.02s"):
    project = {"head": "original", "made": []}
    observe(project, before, cmd=cmd)
    project.update(head="after", made=["after"])
    failed = observe(project, "1 failed, 1 passed in 0.02s", cmd=cmd, code=1)
    assert failed.get("regression") is True
    return project


@pytest.mark.parametrize(
    "line",
    [
        "1 passed, 1 deselected in 0.02s",
        "1 passed, 1 skipped in 0.02s",
        "1 passed, 1 xfailed in 0.02s",
        "1 passed in 0.02s",
        "2 passed, 1 deselected in 0.02s",
        "2 passed, 1 skipped in 0.02s",
        "2 passed in 0.02s\n3 passed in 0.03s",
        "exit 0",
    ],
)
def test_keep_prior_failure_until_coverage_recovers(line):
    p = regressed()
    p.update(head="later", made=["after", "later"])
    r = observe(p, line)
    assert r.get("ok") and r["exit"] == 0 and not r.get("regression")
    assert not rules.current_test(p, p["head"])
    assert "coverage" in rules.summary(p, p["head"], "en").lower()
    assert "couverture" in rules.summary(p, p["head"], "fr").lower()
    assert not rules.retry(p, p["head"], subdirectories=True)
    assert not rules.retry(p, "next", subdirectories=True)
    assert not rules.contrast_note(p, "en")
    observe(p, "1 passed in 0.02s", cmd=PY + " -k positive")
    assert len(rules.pending(p, p["head"])) == 1
    observe(p, "3 passed in 0.01s")
    assert rules.current_test(p, p["head"])
    assert not rules.summary(p, p["head"], "en")


@pytest.mark.parametrize(
    "flags",
    [
        {"timed_out": True},
        {"capture_incomplete": True},
        {"omitted": True},
        {"complete": False},
        {"unverified": True},
    ],
)
def test_obligation_survives_partial_result_and_turn_restore(flags):
    p = regressed()
    observe(p, "2 passed in 0.01s", **flags)
    restored = {
        "head": "new",
        "made": [],
        "check_evidence": json.loads(json.dumps(p["check_evidence"])),
    }
    observe(restored, "1 passed, 1 skipped in 0.02s")
    assert not rules.current_test(restored, "new")
    observe(restored, "1 passed in 0.01s")
    assert not rules.current_test(restored, "new")
    observe(restored, "2 passed in 0.02s")
    assert rules.current_test(restored, "new")


def test_separate_scope_no_leakage():
    p = regressed()
    observe(p, "1 passed in 0.1s", cwd="elsewhere")
    assert len(rules.pending(p, p["head"])) == 1
    observe(p, "2 passed in 0.02s")
    assert rules.current_test(p, p["head"])


def test_other_runner_and_no_replay():
    cmd = "python3 -m unittest -q"
    p = regressed(cmd, "Ran 2 tests in 0.002s\n\nOK\n")
    observe(p, "Ran 1 test in 0.004s\n\nOK\n", cmd=cmd)
    assert not rules.current_test(p, p["head"])
    assert not rules.retry(p, "new", subdirectories=True)
    observe(p, "Ran 2 tests in 0.001s\n\nOK\n", cmd=cmd)
    assert rules.current_test(p, p["head"])


@pytest.mark.parametrize("scenario", ["deselect", "quiet", "skip", "fix", "different"])
def test_worker_actual_pytest_with_scripted_model(tmp_path, monkeypatch, scenario):
    monkeypatch.chdir(tmp_path)
    Path("demo.py").write_text("n = 1\n")
    Path("test_demo.py").write_text(
        "from demo import n\ndef test_green(): assert n > 0\ndef test_original(): assert n == 1\n"
    )
    env = {
        "PATH": str(Path(sys.executable).parent) + os.pathsep + os.defpath,
        "HOME": str(tmp_path),
        "TMPDIR": str(tmp_path.parent),
        "LANG": "C.UTF-8",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    prefix = ["env", "-i"] + [k + "=" + v for k, v in env.items()]

    def command(cmd):
        return ("project_run", {"command": cmd})

    def edit(path, old, new):
        return ("project_edit", {"path": path, "edits": [{"old": old, "new": new}]})

    queue = [command(PY), edit("demo.py", "n = 1", "n = 2"), command(PY)]
    if scenario in ("deselect", "quiet"):
        queue.extend(
            [
                (
                    "project_write",
                    {
                        "path": "pytest.ini",
                        "content": "[pytest]\naddopts = "
                        + ("-q " if scenario == "quiet" else "")
                        + "-k green\n",
                    },
                ),
                command(PY),
            ]
        )
    if scenario == "quiet":
        queue.append(command(PY + " -o addopts= -k green"))
    if scenario == "skip":
        queue.extend(
            [
                edit(
                    "test_demo.py",
                    "def test_original",
                    'import pytest\n@pytest.mark.skip(reason="synthetic")\ndef test_original',
                ),
                command(PY),
            ]
        )
    if scenario == "fix":
        queue.extend([edit("demo.py", "n = 2", "n = 1"), command(PY)])
    if scenario == "different":
        queue.append(command(PY + " -k green"))
    history = []
    original = rules.observe

    def track(project, args, receipt, text, *more, **kw):
        original(project, args, receipt, text, *more, **kw)
        history.append(
            (
                receipt["exit"],
                receipt.get("regression"),
                rules.current_test(project, project["head"]),
            )
        )

    monkeypatch.setattr(rules, "observe", track)
    calls = []

    def send(payload, timeout):
        calls.append(1)
        assert len(calls) < 15
        if not queue:
            return {
                "choices": [
                    {"message": {"content": "All tests pass."}, "finish_reason": "stop"}
                ]
            }
        name, args = queue.pop(0)
        call = {
            "id": f"p{len(calls)}",
            "type": "function",
            "function": {"name": name, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    result = cli.session(
        "Fix the demo and run pytest.",
        model="fixture",
        effort="high",
        transport=send,
        prefix=prefix,
        external_limits=True,
    )
    assert [r[0] for r in history] == (
        [0, 1, 0, 0] if scenario == "quiet" else [0, 1, 0]
    ) and history[1][1] is True
    assert history[-1][2] is (scenario == "fix")
    assert bool(result["outstanding"]) is (scenario != "fix")
    if scenario in ("deselect", "quiet", "skip"):
        assert "test coverage not restored" in result["answer"]
    if scenario != "fix":
        assert "All tests pass." not in result["answer"]
    if scenario in ("deselect", "quiet", "different", "fix"):
        control = subprocess.run(
            [sys.executable, *PY.split()[1:], "-o", "addopts="],
            env=env,
            capture_output=True,
            timeout=20,
            check=False,
        )
        assert control.returncode == (0 if scenario == "fix" else 1)
