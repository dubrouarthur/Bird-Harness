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


from replay78 import proposals


def one(adapt):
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
        path = p / "pkg"
        path.mkdir()
        (path / "demo.py").write_text(
            "".join(
                f"def item_{i:03}(): return {i}  # synthetic rows only\n"
                for i in range(1, 151)
            )
        )
        files.append("pkg/demo.py")
        before = p.joinpath("test_demo.py").read_bytes()
        git("add", "--", *files)
        git("commit", "-qm", "Initial fixture")
        base = git("rev-parse", "HEAD")
        prefix = ["env", "-i", *[k + "=" + v for k, v in env.items()]]

        def act(n, **a):
            return {"type": "function", "function": {"name": n, "arguments": a}}

        def sh(cmd):
            return [act("project_run", command=cmd)]

        req = [sh(cmd) for cmd in proposals("mix")]
        prompted = 0
        commit = "git commit -m repair -- utils.py"
        suite = "python3 -m pytest -q -p no:cacheprovider test_demo.py"
        path_to_fix = [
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
            sh(commit),
            sh("git status --short"),
        ]
        sent = []

        def send(payload, timeout):
            nonlocal prompted
            sent.append(payload)
            if (
                adapt
                and not prompted
                and any(
                    "No new source lines" in row.get("content", "")
                    for row in payload["messages"]
                    if row["role"] == "user"
                )
            ):
                prompted = len(sent)
                req[prompted - 1 :] = path_to_fix
            i = len(sent) - 1
            if i >= len(req):
                assert i < len(req) + 5
                return {
                    "choices": [
                        {"message": {"content": "Finished."}, "finish_reason": "stop"}
                    ]
                }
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

        json.loads(trace.read_text())
        trace.unlink()
        actual = git("rev-list", "--count", base + "..HEAD")
        assert p.joinpath("test_demo.py").read_bytes() == before
        assert git("diff", "--name-only", base) == ("utils.py" if actual == "1" else "")
        assert result["provider_requests"] == len(sent)
        return {
            "version": b.VERSION,
            "respond_to_notice": int(adapt),
            "notice_at": prompted,
            "requests": len(sent),
            "actions": result["calls"],
            "commits": actual,
            "stop": result["stop"],
            "failed_before": int("1 failed in" in "".join(got)),
            "passed_after": int("1 passed in" in "".join(got)),
            "tests_unchanged": 1,
            "clean": int(not git("status", "--porcelain")),
        }


if __name__ == "__main__":
    rows = [one(False), one(True)]
    out = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
