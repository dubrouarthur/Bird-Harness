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


def one(batch, plan):
    with tempfile.TemporaryDirectory(dir=root) as d:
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
        if plan:
            req.append(todos())
        for i in range(0, len(files), batch):
            req.append([act("project_read", path=f) for f in files[i : i + batch]])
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
                sh("git diff --check"),
                sh("git add -- utils.py"),
                sh("git commit -m repair -- utils.py"),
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
        warnings = sum(
            "pre-edit assertion failed" in m.get("content", "")
            for m in sent[-1]["messages"]
            if m.get("role") == "user"
        )
        assert (
            git("status", "--porcelain") == ""
            and git("diff", "--name-only", base, "HEAD") == "utils.py"
        )
        assert git("rev-list", "--count", base + "..HEAD") == "1"
        assert p.joinpath("test_demo.py").read_bytes() == before
        assert any("1 failed in" in msg for msg in got) and any(
            "1 passed in" in msg for msg in got
        )
        assert not result["outstanding"] and result["stop"] == "answer"
        assert len(got) == sum(len(x) for x in req)
        after_reads = [
            m.get("content", "")
            for m in sent[int(plan) + len(files) // batch]["messages"]
            if m.get("role") == "tool"
        ]
        assert sum("Total lines:" in x for x in after_reads) == len(files), [
            str(s.splitlines()[1:2])[:42] for s in after_reads
        ]
        return {
            "version": b.VERSION,
            "batch": batch,
            "plan": plan,
            "reads": len(files),
            "calls": len(sent),
            "tools": len(got),
            "wire_bytes": sum(
                len(json.dumps(m, ensure_ascii=False).encode()) for m in sent
            ),
            "reminder": warnings,
            "tests_unchanged": 1,
            "failed_before": 1,
            "passed_after": 1,
            "commits": 1,
            "clean": 1,
        }


if __name__ == "__main__":
    rows = [one(1, False)]
    if b.VERSION.endswith("76"):
        rows.extend([one(3, False), one(3, True)])
    out = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
