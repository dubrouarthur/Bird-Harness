"""Exercise the explicit transaction through the real loop, tool schema, worker and Git."""
import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli


@pytest.mark.parametrize("case", [
    "tracked", "edit", "new", "staged", "duplicate", "missing", "no-request", "initial-dirty",
    "wrong-branch", "ordinary", "contract", "wrong-path", "title", "extra", "modified", "partial", "formatted", "oversize", "second-drift",
    "shell-only", "repeat", "no-prefix", "changed-branch", "append", "hard-link", "dot-path",
])
def test_local_delivery(tmp_path, monkeypatch, case):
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
    if case == "shell-only":
        actions.append(shell("echo changed > calc.py"))
    elif case == "edit":
        actions.append(("project_edit", dict(path="calc.py", edits=[{"old":"value = 1", "new":"value = 2"}])))
    else:
        actions.append(("project_write", dict(path="calc.py", content="value = 2\n")))
    paths = ["calc.py"]
    title = "Fix calc."
    if case == "new":
        paths.append("tests/test_calc.py")
        actions.append(("project_write", dict(path=paths[1], content="from calc import value\nassert value == 2\n")))
    if case == "duplicate":
        paths *= 2
    if case == "dot-path":
        paths = ["../calc.py"]
    if case == "wrong-path":
        paths = ["unrelated.py"]
    if case == "title":
        title = "Fix; touch injected"
    if case == "extra":
        actions.append(shell("echo unrelated > extra.txt"))
    if case == "hard-link":
        actions.append(shell("ln calc.py .git/other"))
    if case == "modified":
        actions.append(shell("echo modified > calc.py"))
    if case == "formatted":
        actions.append(shell("printf 'value=2\\n' > calc.py"))
    if case == "oversize":
        actions.append(shell("head -c 1000001 /dev/zero > calc.py"))
    if case == "second-drift":
        paths.append("tests/test_calc.py")
        actions.append(("project_write", dict(path=paths[1], content="value = 1\n")))
        actions.append(shell("printf 'value=1\\n' > tests/test_calc.py"))
    if case == "append":
        actions.append(("project_write", dict(path="calc.py", content="# extra\n", append=True)))
    if case == "changed-branch":
        actions.append(shell("git switch main"))
    if case in ("partial", "staged"):
        actions.append(shell("git add -- calc.py"))
        if case == "partial":
            actions.append(("project_write", dict(path="calc.py", content="value = 3\n")))
    actions.append(("project_commit", {"paths": paths, "message": title}))
    if case == "repeat":
        actions.append(actions[-1])

    seen, notes = [], []

    def send(payload, timeout):
        seen.append(any(t["function"]["name"] == "project_commit" for t in payload.get("tools", [])))
        assert len(seen) <= 16
        notes.extend(row.get("content") or "" for row in payload["messages"] if row["role"] == "tool")
        if not actions:
            return dict(choices=[dict(message=dict(content="Review."), finish_reason="stop")])
        name, args = actions.pop(0)
        call = dict(type="function", id=f"op{len(seen)}", function=dict(name=name, arguments=args))
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])

    r = cli.session(task, model="fixture", effort="high", transport=send, external_limits=case!="ordinary",
                    prefix=[] if case=="no-prefix" else ["env"],
                    git_contract={"path":"calc.py"} if case=="contract" else None)
    assert not actions
    assert seen[0] == (case not in ("missing","initial-dirty","ordinary","no-request","contract","no-prefix"))
    assert git("rev-parse", "main") == base
    assert not Path("injected").exists()
    assert "user.email" not in git("config", "--local", "--list")
    if case in ("tracked", "edit", "new", "staged", "repeat"):
        assert git("rev-parse", "HEAD") != base, notes[-6:]
        assert git("show", "HEAD:calc.py") == "value = 2"
        assert git("rev-list", "--count", base+"..HEAD") == "1"
        assert sorted(git("diff","--name-only",base,"HEAD").splitlines()) == sorted(paths)
        assert not git("status", "--short")
        assert any("Local commit verified" in s and "does not verify tests" in s for s in notes)
        if case != "repeat":
            assert not r["outstanding"]
    else:
        assert git("rev-parse", "HEAD") == base
        assert not any("Local commit verified" in s for s in notes)
        if case == "partial":
            assert git("show", ":calc.py") == "value = 2"
            assert Path("calc.py").read_text() == "value = 3\n"

        if case in ("modified","formatted","second-drift"):
            pos = 2 if case == "second-drift" else 1
            assert any(f"File content changed at item {pos}." in s
                       and "Reading does not refresh" in s and "Do not repeat" in s for s in notes)
            assert not git("diff", "--cached", "--name-only")
        if case in ("hard-link","oversize"):
            assert any("File safety check failed at item 1." in s for s in notes)
            assert not any("File content changed at item" in s for s in notes)
            assert not git("diff", "--cached", "--name-only")
