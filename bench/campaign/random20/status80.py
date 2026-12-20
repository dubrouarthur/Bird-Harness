"""One real Git repository per run, local pytest and scripted model requests."""

import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from birds import standalone as cli


def trial(name):
    original = Path.cwd()
    with tempfile.TemporaryDirectory(dir=original) as folder:
        root = Path(folder)
        env = {
            "PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin",
            "HOME": folder,
            "TMPDIR": folder,
            "LANG": "C.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
        }

        def git(*args):
            return subprocess.check_output(
                ["git", *args], cwd=folder, env=env, text=True, timeout=10
            ).strip()

        git("init", "-q", "-b", "main")
        git("config", "user.name", "Local Test")
        git("config", "user.email", "local@example.invalid")
        root.joinpath("utils.py").write_text("def add(a,b): return a-b\n")
        before = "from utils import add\n\ndef test_total(): assert add(2,1) == 3\n"
        root.joinpath("test_demo.py").write_text(before)
        git("add", "--", "test_demo.py", "utils.py")
        git("commit", "-qm", "Initial fixture")
        base = git("rev-parse", "HEAD")
        prefix = ["env", "-i", *(f"{key}={value}" for key, value in env.items())]
        suite = "python3 -m pytest -q -p no:cacheprovider test_demo.py"

        def tool(action, **args):
            return {"type": "function", "function": {"name": action, "arguments": args}}

        def run(command):
            return tool("project_run", command=command)

        calls = [
            run(suite),
            tool(
                "project_edit",
                path="utils.py",
                edits=[{"old": "return a-b", "new": "return a+b"}],
            ),
            run(suite),
        ]
        reviews = [
            "git diff --name-only",
            "git diff --stat",
            "git status --short",
            "git diff --numstat",
            "git branch --show-current",
            "git rev-parse --short HEAD",
            "git log -1 --oneline",
            "git diff --summary",
        ]
        if name != "light":
            calls.extend(run(command) for command in reviews)
        commit = (
            "git commit -m 'fix #123' -- utils.py"
            if name == "issue"
            else "git commit -m repair -- utils.py"
        )
        calls.extend(
            run(command)
            for command in ["git diff --check", "git add -- utils.py", commit]
        )
        status = (
            "git status --short && true" if name == "chain" else "git status --short"
        )
        calls.append(run(status))
        if name == "repeat":
            calls.append(run(status))
        sent, emitted = [], []

        def send(payload, timeout):
            i = len(sent)
            sent.append(payload)
            assert i < len(calls) + 6
            if i < len(calls):
                action = dict(calls[i], id=f"call{i}")
                if name == "dirty" and i == len(calls) - 1:
                    root.joinpath("other.txt").write_text("Another change\n")
                return {
                    "choices": [
                        {
                            "message": {"tool_calls": [action]},
                            "finish_reason": "tool_calls",
                        }
                    ]
                }
            return {
                "choices": [
                    {"message": {"content": "Finished."}, "finish_reason": "stop"}
                ]
            }

        rpc = cli.Project.rpc

        def record(self, name, args):
            emitted.append((name, args.get("command", "")))
            return rpc(self, name, args)

        try:
            os.chdir(folder)
            with patch.object(cli.Project, "rpc", record):
                result = cli.session(
                    "Fix the sum and commit your changes.",
                    transport=send,
                    prefix=prefix,
                    model="fixture",
                    effort="high",
                    external_limits=True,
                )
        finally:
            os.chdir(original)
        tools = [
            m.get("content", "")
            for m in sent[-1]["messages"]
            if m.get("role") == "tool"
        ]
        red = sum("1 failed in" in text for text in tools)
        green = sum("1 passed in" in text for text in tools)
        assert red == green == 1
        assert root.joinpath("test_demo.py").read_text() == before
        assert len(tools) == len(calls)
        commits = int(git("rev-list", "--count", base + "..HEAD"))
        assert commits == 1 and git("diff", "--name-only", base, "HEAD") == "utils.py"
        assert bool(git("status", "--short")) == (name == "dirty")
        after = emitted[emitted.index(("project_run", commit)) + 1 :]
        return {
            "case": name,
            "calls": len(sent),
            "tools": len(tools),
            "commits": commits,
            "post_shell": sum(op == "project_run" for op, cmd in after),
            "post_receipts": sum(op == "git_receipt" for op, cmd in after),
            "proof": sum("An independent Git check confirms" in text for text in tools),
            "repeated_advice": sum(
                "Review with git status --short" in text for text in tools
            ),
            "refused": sum("Command not run" in text for text in tools),
            "red": red,
            "green": green,
            "outstanding": int(bool(result["outstanding"])),
        }


if __name__ == "__main__":
    writer = None
    for case in ["light", "review", "issue", "repeat", "dirty", "chain"]:
        row = trial(case)
        if writer is None:
            writer = csv.DictWriter(sys.stdout, fieldnames=row, lineterminator="\n")
            writer.writeheader()
        writer.writerow(row)
        sys.stdout.flush()
