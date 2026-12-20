"""Final-turn recovery with a real, local worker. Only the provider is scripted."""
import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli


@pytest.mark.parametrize("case", [
    "tracked", "new", "staged", "failed", "committed", "initial-dirty", "ordinary", "no-request",
    "wrong-branch", "declined", "stalled", "stalled-declined", "no-change", "missing", "contract",
])
def test_one_final_git_review(tmp_path, monkeypatch, case):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))

    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("value = 1\n")
    git("add", "calc.py")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    if case == "initial-dirty":
        Path("another.txt").write_text("not ours\n")
    task = "Fix calc on a new branch from main and commit your changes."
    if case == "no-request":
        task = "Fix calc on a new branch from main. Do not commit."
    if case == "missing":
        task = task.replace("from main", "from source")
    def shell(cmd):
        return ("project_run", {"command": cmd})
    actions = [] if case == "wrong-branch" else [shell("git switch -c revision")]
    if case != "no-change":
        actions += [("project_write", dict(path="calc.py", content="value = 2\n"))]
    if case == "new":
        actions += [("project_write", dict(path="test_calc.py", content="from calc import value\nassert value == 2\n"))]
    if case == "failed":
        actions += [shell("python -c 'assert False'")]
    if case == "staged":
        actions += [shell("git add -- calc.py")]
    if case == "committed":
        actions += [shell("git add -- calc.py"), shell("git commit -m 'fix' -- calc.py")]
    if case.startswith("stalled"):
        actions += [("project_read", {"path":"calc.py"})] * 24
    seen = []
    calls = 0
    arm = case in ("tracked", "new", "staged", "failed", "stalled")

    def send(payload, timeout):
        nonlocal calls
        calls += 1
        assert calls <= 38
        for row in payload["messages"]:
            if row["role"] == "user" and "Delivery review." in row["content"]:
                if not seen and arm:
                    names = "calc.py test_calc.py" if case == "new" else "calc.py"
                    actions[:] = [shell("git status --short"), shell("git diff --stat")]
                    if case == "failed":
                        actions.append(shell("python -c 'from calc import value; assert value == 2'"))
                    if case != "staged":
                        actions.append(shell("git add -- " + names))
                    actions.extend([shell("git commit -m 'fix' -- " + names), shell("git status --short")])
                seen.append(row["content"])
        if not actions:
            return dict(choices=[dict(message=dict(content="Review."), finish_reason="stop")])
        name, args = actions.pop(0)
        call = dict(type="function", id=f"op{calls}", function=dict(name=name, arguments=args))
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])

    r = cli.session(task, model="fixture", effort="high", transport=send, external_limits=case!="ordinary",
                    prefix=["env"], git_contract={"path":"calc.py"} if case=="contract" else None)
    if case in ("declined", "stalled-declined") or arm:
        assert seen
        assert r["work_counters"]["finish_review"] == 1
        assert r["work_counters"]["gates"] <= 2
        if case.startswith("stalled"):
            assert r["work_counters"]["idle_finish_review"] == 1
        if case == "failed":
            assert "Full verification is not established" in seen[0]
    else:
        assert not seen
    assert git("rev-parse", "main") == base
    if arm or case=="committed":
        assert git("show", "HEAD:calc.py") == "value = 2"
        assert git("rev-list", "--count", base+"..HEAD") == "1"
        assert not git("status", "--short")
    else:
        assert git("rev-parse", "HEAD") == base
    if case.endswith("declined"):
        assert r["outstanding"] and git("status", "--short")
