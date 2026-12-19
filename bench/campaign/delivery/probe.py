"""Offline Git delivery scenarios. All actions are scripted, no inference or credentials."""
import contextlib
import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from birds import standalone


def action(tool, **args):
    return {"tool_calls": [{"id": "test", "type": "function", "function": {"name": tool, "arguments": args}}]}


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.check_output(["git", *args], text=True, timeout=10, env=env).strip()


def scenario(case, runner, external):
    task = "Fix the calculation in rate.py, run tests and commit your changes."
    test = "python3 -m " + runner
    bad, good = "def fee(n): return n - 10\n", "def fee(n): return n + 1\n"

    def command(cmd):
        return action("project_run", command=cmd)

    def write(value):
        return action("project_write", path="rate.py", content=value)

    done = {"content": "Done."}
    check = command(test)
    commit = command("git add -- rate.py && git commit -m 'Repair fee' -- rate.py")
    scripts = {
        "repair": [write(bad), check, done, write(good), check, done, commit, done],
        "recheck": [write(bad), check, done, write(good), done, done, commit, done],
        "early": [done, write(good), check, done, commit, done],
        "direct": [write(good), check, commit, done],
        "no_commit": [write(good), check, done, done],
        "late_commit": [write(good)] + [command(f"printf '%s' item{i}") for i in range(8)] + [check, done, commit, done],
        "last_check": [write(good)] + [command(f"printf '%s' item{i}") for i in range(7)] + [check, done, commit, done],
        "late_test": [write(good)] + [command(f"printf '%s' item{i}") for i in range(8)] + [check, done],
    }
    script = scripts[case]
    if case in {"no_commit", "late_test"}:
        task = "Fix the calculation in rate.py and run tests. Do not commit."
    start = Path.cwd()
    count = 0
    issued = []
    observed = []

    def send(payload, timeout):
        nonlocal count
        cmd = script[count] if count < len(script) else done
        count += 1
        assert count <= len(script) + 3
        if cmd is commit:
            issued.append(count)
        for msg in payload["messages"]:
            if msg["role"] == "tool" and "exit 0" in str(msg.get("content")):
                body = msg["content"]
                if "1 passed" in body or ("Ran 1 test" in body and "OK" in body):
                    observed.append(True)
        reason = "tool_calls" if "tool_calls" in cmd else "stop"
        return {"choices": [{"message": cmd, "finish_reason": reason}]}

    with tempfile.TemporaryDirectory() as folder:
        os.chdir(folder)
        try:
            git("init", "--template=", "-q", "-b", "main")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.invalid")
            git("config", "commit.gpgsign", "false")
            git("config", "core.hooksPath", os.devnull)
            Path(".gitignore").write_text("__pycache__/\n.pytest_cache/\n")
            Path("rate.py").write_text("def fee(n): return n\n")
            Path("test_rate.py").write_text(
                "import unittest\nfrom rate import fee\nclass Case(unittest.TestCase):\n"
                "    def test_fee(self): self.assertEqual(fee(1), 2)\n")
            git("add", "--", "rate.py", "test_rate.py", ".gitignore")
            git("commit", "-qm", "Base")
            initial = git("rev-parse", "HEAD")
            with contextlib.redirect_stdout(sys.stderr):
                result = standalone.session(task, transport=send, model="script", effort="high", prefix=[],
                                            external_limits=external, max_steps=40)
            changes = int(git("rev-list", "--count", initial + "..HEAD"))
            current = git("status", "--porcelain")
            if case in {"no_commit", "late_test"}:
                correct = not changes and Path("rate.py").read_text() == good and not issued
            else:
                correct = (changes == 1 and not current and git("show", "HEAD:rate.py") == good.strip()
                           and git("diff", "--name-only", initial, "HEAD") == "rate.py" and len(issued) == 1)
            assert not changes or issued, "commit without a scripted tool call"
            return [case, runner, "external" if external else "local", count, int(bool(observed)), changes,
                    int(bool(correct and observed and not result["outstanding"] and result["stop"] == "answer"))]
        finally:
            os.chdir(start)


def cache_case(runner):
    """Fixed mtime only here. The other cases use different lengths for draft and repair."""
    start = Path.cwd()
    with tempfile.TemporaryDirectory() as folder:
        os.chdir(folder)
        try:
            project = standalone.Project([], [])
            Path("test_rate.py").write_text(
                "import unittest\nfrom rate import fee\nclass Case(unittest.TestCase):\n"
                "    def test_fee(self): self.assertEqual(fee(1), 2)\n")
            statuses = []
            for sign in ("-", "+"):
                project.execute("project_write", {"path": "rate.py", "content": f"def fee(n): return n {sign} 1\n"})
                os.utime("rate.py", (1700000000, 1700000000))
                row = project.execute("project_run", {"command": "python3 -m " + runner})
                statuses.append(project.state["last_run"]["exit"])
            assert statuses[0] == 1
            ok = statuses[1] == 0 and ("1 passed" in row or ("Ran 1 test" in row and "OK" in row))
            return ["cache", runner, "worker", 0, int(ok), 0, int(ok)]
        finally:
            os.chdir(start)


if __name__ == "__main__":
    # Isolate all subprocesses, including those started by the harness, from user Git settings.
    home = tempfile.TemporaryDirectory()
    os.environ["HOME"] = home.name
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["case", "runner", "limits", "script_turns", "test_seen", "commits", "ok"])
    for runner in ("unittest", "pytest -q"):
        writer.writerow(cache_case(runner))
        for external in (False, True):
            for case in ("direct", "no_commit", "late_test", "late_commit", "last_check", "early", "repair", "recheck"):
                writer.writerow(scenario(case, runner, external))
                sys.stdout.flush()
