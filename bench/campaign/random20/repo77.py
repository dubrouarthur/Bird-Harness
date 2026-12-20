"""Scripted model, real local Git and pytest. No remote, credentials or provider."""

import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from birds import standalone as b

root = Path.cwd()


def one(label, group, noise, issue):
    batch, plan = 3, False
    with (
        tempfile.TemporaryDirectory(dir=root) as d,
        tempfile.TemporaryDirectory(dir=root) as outside,
    ):
        trace = Path(outside) / "audit.json"
        p = Path(d)
        env = {
            "HOME": d,
            "TMPDIR": d,
            "PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "LANG": "C.UTF-8",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
        }

        def git(*args):
            return subprocess.check_output(
                ["git", *args], cwd=d, env=env, text=True, stderr=subprocess.PIPE
            ).strip()

        git("init", "-q", "-b", "main")
        git("config", "user.name", "Local test")
        git("config", "user.email", "qa@example.invalid")
        files = ["utils.py", "test_demo.py", "README.md"]
        for k in range(3):
            files.extend(f"src_{3 * k + j}.py" for j in range(3))
        for i, name in enumerate(files):
            (p / name).write_text(f"# Source {i}\n")
        p.joinpath("utils.py").write_text("def add(a,b): return a-b\n")
        p.joinpath("test_demo.py").write_text(
            "from utils import add\n\ndef test_total(): assert add(2,1) == 3\n"
        )
        before = p.joinpath("test_demo.py").read_bytes()
        git("add", "--", *files)
        git("commit", "-qm", "Initial fixture")
        base = git("rev-parse", "HEAD")
        prefix = ["env", "-i", *[k + "=" + v for k, v in env.items()]]

        def act(n, **a):
            return {"type": "function", "function": {"name": n, "arguments": a}}

        def todos(done=False):
            return [
                act(
                    "todo_write",
                    todos=[
                        {
                            "text": "Check behavior before and after the edit",
                            "status": "done" if done else "in_progress",
                        }
                    ],
                )
            ]

        def sh(cmd):
            return [act("project_run", command=cmd)]

        req = []
        if not group:
            req.extend([sh("git status --short"), sh("git diff --stat")])
        for i in range(0, len(files), batch):
            b0 = [act("project_read", path=f) for f in files[i : i + batch]]
            if group and i in (0, 3):
                b0 = b0[:2] + sh("git status --short" if i == 0 else "git diff --stat")
            req.append(b0)
        if group:
            req.append([act("project_read", path=files[k]) for k in (2, 5)])
        pre = len(req)
        inspections = [
            "git diff --name-only",
            "git diff --stat",
            "git status --short",
            "git diff --numstat",
            "git branch --show-current",
            "git rev-parse --short HEAD",
            "git log -1 --oneline",
            "git diff --summary",
        ]
        commit = (
            "git commit -m 'fix #123' -- utils.py"
            if issue
            else "git commit -m repair -- utils.py"
        )
        suite = "python3 -m pytest -q -p no:cacheprovider test_demo.py"
        req.extend(
            [
                sh(suite),
                [
                    act(
                        "project_edit",
                        path="utils.py",
                        edits=[{"old": "return a-b", "new": "return a+b"}],
                    )
                ],
                sh(suite),
                *(sh(cmd) for cmd in inspections[:noise]),
                sh("git diff --check"),
                sh("git add -- utils.py"),
                sh(commit),
                sh("git status --short"),
            ]
        )
        if plan:
            req.append(todos(True))
        sent = []

        def send(payload, timeout):
            sent.append(payload)
            i = len(sent) - 1
            if i >= len(req):
                assert i < len(req) + 5
                return {
                    "choices": [
                        {"message": {"content": "Finished."}, "finish_reason": "stop"}
                    ]
                }
            if len(req[i]) > 1:
                assert payload.get("parallel_tool_calls") is not False
            if plan:
                assert "todo_write" in [t["function"]["name"] for t in payload["tools"]]
            actions = [dict(c, id=f"c{i}_{j}") for j, c in enumerate(req[i])]
            return {
                "choices": [
                    {"message": {"tool_calls": actions}, "finish_reason": "tool_calls"}
                ]
            }

        try:
            os.chdir(d)
            result = b.session(
                "Fix the sum and commit your changes.",
                transport=send,
                prefix=prefix,
                trajectory=trace,
                model="fixture",
                effort="high",
                external_limits=True,
            )
        finally:
            os.chdir(root)
        got = [
            m.get("content", "")
            for m in sent[-1]["messages"]
            if m.get("role") == "tool"
        ]

        observed = json.loads(trace.read_text())
        trace.unlink()
        actual = git("rev-list", "--count", base + "..HEAD")
        assert p.joinpath("test_demo.py").read_bytes() == before
        assert git("diff", "--name-only", base) == "utils.py"
        assert git("diff", "--name-only", base, "HEAD") == (
            "utils.py" if actual == "1" else ""
        )
        assert ("1 failed in" in "".join(got)) and ("1 passed in" in "".join(got))
        first = [m for m in sent[pre]["messages"] if m.get("role") == "tool"]
        assert sum("Total lines:" in m.get("content", "") for m in first) == 12
        if b.VERSION.endswith("77"):
            assert result["provider_requests"] == len(sent)
            assert observed["agent"]["version"] == b.VERSION
            assert observed["extra"]["provider_requests"] == len(sent)
            assert sum(len(s.get("tool_calls", [])) > 1 for s in observed["steps"]) == (
                5 if group else 4
            )
        return {
            "version": b.VERSION,
            "scenario": label,
            "requests": len(sent),
            "actions": result["calls"],
            "groups": sum(len(s.get("tool_calls", [])) > 1 for s in observed["steps"]),
            "version_matches": int(observed["agent"]["version"] == b.VERSION),
            "commits": actual,
            "clean": int(not git("status", "--porcelain")),
            "refusals": sum("Command not run" in x for x in got),
            "failed_before": 1,
            "passed_after": 1,
            "tests_unchanged": 1,
        }


if __name__ == "__main__":
    rows = [
        one("simple", False, 0, False),
        one("issue", False, 0, True),
        one("simple-8", False, 8, False),
        one("issue-8", False, 8, True),
    ]
    if b.VERSION.endswith("77"):
        rows.append(one("grouped", True, 0, False))
    out = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
