"""Offline diagnostic using a scripted transport, the real project loop and real subprocesses."""
import contextlib
import csv
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from birds import standalone

RUNNERS = {"unittest": "python3 -m unittest", "pytest": "python3 -m pytest -q", "node": "node --test"}
# The expected unresolved flag and the exact sequence of observed suite exit codes
# are specified independently of the harness verdict, including expected automatic rechecks.
CASES = {
    "cd_fail_probe": (1, "1"),
    "cd_other_green": (1, "10"),
    "cd_skipped": (1, "0"),
    "cd_quote": (1, "1"),
    "cd_nested": (1, "1"),
    "cd_env": (1, "1"),
    "cd_pipe": (1, "0"),
    "stale_write": (1, "0"),
    "stale_shell": (1, "0"),
    "cd_fixed": (0, "10"),
    "cd_green": (0, "0"),
    "cwd_alias": (0, "10"),
    "cwd_root": (0, "10"),
    "cwd_sibling": (1, "10"),
    "cwd_same": (0, "10"),
    "cwd_again_red": (1, "01"),
    "cwd_again_green": (0, "10"),
    "touch_green": (1, "0"),
    "touch_red": (1, "1"),
    "touch_explicit": (0, "00"),
    "touch_then_edit": (1, "00"),
    "external_change": (1, "0"),
}


def fixture(folder, runner, value, *, skip=False, touch=""):
    p = Path(folder)
    p.mkdir(parents=True, exist_ok=True)
    (p / "value").write_text(value)
    if runner == "node":
        mark = ".skip" if skip else ""
        (p / "check.test.cjs").write_text(
            "const fs = require('node:fs');\n"
            f"require('node:test'){mark}('result', () => {{\n"
            + ("if (!fs.existsSync('report')) " if touch == "once" else "")
            + ("fs.appendFileSync('report', 'x');\n" if touch else "")
            + "require('node:assert').equal(fs.readFileSync('value', 'utf8'), 'correct');\n});\n")
    else:
        (p / "test_result.py").write_text(
            "from pathlib import Path\nimport unittest\nclass Case(unittest.TestCase):\n"
            + ("    @unittest.skip('skip')\n" if skip else "")
            + "    def test_result(self):\n"
            + ("        if not Path('report').exists():\n    " if touch == "once" else "")
            + ("        with Path('report').open('a') as f: f.write('x')\n" if touch else "")
            + "        self.assertEqual(Path('value').read_text(), 'correct')\n")


def run_case(runner, case):
    suite = RUNNERS[runner]
    target = {"cd_quote": "team a", "cd_nested": "team/a", "cwd_root": "."}.get(case, "a")
    good = case in ("cd_green", "stale_write", "stale_shell", "cwd_again_red", "touch_green", "touch_explicit", "touch_then_edit", "external_change")
    touch = "once" if case in {"touch_explicit", "touch_then_edit"} else "always" if case.startswith("touch_") else ""
    fixture(target, runner, "correct" if good else "wrong", skip=case == "cd_skipped", touch=touch)
    if case in {"cd_other_green", "cwd_sibling"}:
        fixture("b", runner, "correct")

    def check(cmd, directory=""):
        return "project_run", {"command": cmd, "directory": directory}

    def save(value):
        return "project_write", {"path": str(Path(target) / "value"), "content": value}

    scoped = check("cd a && " + suite)
    direct = check(suite, "a")
    probe = check("pwd")
    fixed = save("correct")
    script = {
        "cd_fail_probe": [scoped, probe],
        "cd_other_green": [scoped, check("cd b && " + suite)],
        "cd_skipped": [scoped, probe],
        "cd_quote": [check("cd 'team a' && " + suite), probe],
        "cd_nested": [check("cd team/a && " + suite), probe],
        "cd_env": [check("cd a && env MODE=qa " + suite), probe],
        "cd_pipe": [check("cd a && " + suite + " 2>&1 | cat"), probe],
        "stale_write": [scoped, save("wrong"), probe],
        "stale_shell": [scoped, check("printf wrong > a/value"), probe],
        "cd_fixed": [scoped, fixed, scoped],
        "cd_green": [scoped, probe],
        "cwd_alias": [check(suite, "./a/"), fixed, direct],
        "cwd_root": [check(suite, "."), fixed, check(suite)],
        "cwd_sibling": [direct, check(suite, "b")],
        "cwd_same": [direct, fixed, direct],
        "cwd_again_red": [direct, save("wrong")],
        "cwd_again_green": [direct, fixed],
        "touch_green": [direct],
        "touch_red": [direct],
        "touch_explicit": [direct, direct],
        "touch_then_edit": [direct, direct, save("wrong")],
        "external_change": [direct],
    }[case]
    calls = []
    observed = []
    worker = []
    original = standalone.Project.execute
    raw = standalone.Project.rpc

    def rpc(self, kind, args):
        worker.append(kind)
        return raw(self, kind, args)

    def execute(self, name, args):
        result = original(self, name, args)
        if name == "project_run" and suite in args["command"]:
            observed.append(str(self.state["last_run"]["exit"]))
        return result

    def send(payload, timeout):
        i = len(calls)
        calls.append(i)
        assert i < len(script) + 6
        if i == len(script) and case == "external_change":
            # Simulate another writer while the last model response is in flight.
            (Path(target) / "value").write_text("wrong")
        if i >= len(script):
            return {"choices": [{"message": {"content": "All checks passed."}, "finish_reason": "stop"}]}
        tool, args = script[i]
        action = {"id": f"call_{i}", "type": "function", "function": {"name": tool, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [action]}, "finish_reason": "tool_calls"}]}

    with (patch.object(standalone.Project, "execute", execute), patch.object(standalone.Project, "rpc", rpc),
          contextlib.redirect_stdout(sys.stderr)):
        result = standalone.session("Check the saved result and report unresolved tests.",
                                    transport=send, model="script", effort="high", prefix=[])
    unresolved = int(bool(result["outstanding"]))
    exits = "".join(observed)
    writes = len((Path(target) / "report").read_text()) if touch else 0
    expected, sequence = CASES[case]
    ok = (result["stop"] == "answer" and unresolved == expected and exits == sequence
          and writes == int(bool(touch)) and (not expected or "All checks passed." not in result["answer"]))
    return [case, runner, len(calls), exits, writes, unresolved, int(ok), len(worker), worker.count("head")]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["case", "runner", "script_turns", "suite_exits", "writes", "unresolved", "ok", "worker_calls", "revision_reads"])
    start = Path.cwd()
    with tempfile.TemporaryDirectory() as home:
        os.environ["HOME"] = home
        for runtime in RUNNERS:
            for case in CASES:
                with tempfile.TemporaryDirectory() as folder:
                    os.chdir(folder)
                    try:
                        writer.writerow(run_case(runtime, case))
                        sys.stdout.flush()
                    finally:
                        os.chdir(start)
