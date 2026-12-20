"""One read-only review of changes left outside a requested commit."""
import os
from pathlib import Path
import subprocess

import pytest

from birds import standalone as cli


@pytest.mark.parametrize("case", [
    "late", "staged", "new", "decline", "already_clean", "unrelated",
    "wrong_branch", "ordinary", "dirty_start", "changed_base", "contract",
    "decline_idle", "tested_before_edit", "late_failure", "timed_out",
])
def test_review_against_new_tip(tmp_path, monkeypatch, case):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))
    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("n=1\n")
    git("add", "calc.py")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    if case == "dirty_start":
        Path("other").write_text("unrelated\n")
    def run(command, **kw):
        return "project_run", dict(command=command, **kw)
    def write(path, content):
        return "project_write", dict(path=path, content=content)

    actions = [run("git switch -c revision"), write("calc.py", "n=2\n"),
               run("git add -- calc.py"), run("git commit -m initial -- calc.py")]
    if case in ("dirty_start", "ordinary"):
        actions[3] = run("git -c user.name=Local -c user.email=t@example.invalid commit -m initial -- calc.py")
    if case == "tested_before_edit":
        actions.append(run("node --test"))
    if case == "wrong_branch":
        actions.append(run("git switch -c different"))
    if case == "changed_base":
        actions.append(run("git branch -f main HEAD"))
    path = "new.py" if case == "new" else "calc.py"
    if case != "already_clean":
        actions.append(write(path, "n=3\n"))
    if case == "staged":
        actions.append(run("git add -- calc.py"))
    if case == "unrelated":
        actions.append(run("echo unrelated > note.txt"))
    if case == "late_failure":
        actions.append(run("python3 -c 'assert False'"))
    if case == "timed_out":
        actions.append(run("sleep 5", timeout_s=1))
    if case == "decline_idle":
        actions.extend([("project_read", dict(path="calc.py"))]*20)
    accept = case in {"late","staged","new","tested_before_edit"}
    expect = accept or case in {"decline", "decline_idle", "late_failure", "unrelated"}
    seen = set()
    turns = iter(range(50))
    def send(payload, timeout):
        i = next(turns)
        for k,m in enumerate(payload["messages"]):
            if m["role"] == "user" and "Changes remain outside the existing commit" in m["content"] and k not in seen:
                seen.add(k)
                assert git("rev-list","--count",base+"..HEAD") == "1"
                assert git("status","--short")
                if case in {"late_failure","tested_before_edit"}:
                    assert "Full verification is not established" in m["content"]
                if accept:
                    actions[:] = [run("git status --short"), run("git diff HEAD --stat"),
                                  run("git add -- "+path), run("git commit -m followup -- "+path)]
        if not actions:
            return dict(choices=[dict(message=dict(content="Review."),finish_reason="stop")])
        name, args = actions.pop(0)
        call = dict(type="function",id=f"cmd{i}",function=dict(name=name, arguments=args))
        return dict(choices=[dict(message=dict(tool_calls=[call]),finish_reason="tool_calls")])

    result = cli.session("Fix calc on a new branch from main and commit your changes.", model="fixture",
                         effort="high", prefix=["env"], transport=send, external_limits=case!="ordinary",
                         git_contract={"path":"calc.py"} if case=="contract" else None)
    assert len(seen) == int(expect)
    assert result["work_counters"].get("after_commit_review",0) == int(expect)
    assert result["work_counters"]["gates"] <= 2
    if case != "changed_base":
        assert git("rev-parse","main") == base
    if accept:
        assert git("show","HEAD:"+path) == "n=3" and not git("status","--short")
        assert git("rev-list","--count",base+"..HEAD") == "2"
    elif case != "already_clean":
        assert git("status","--short")
        assert not git("diff","--cached","--name-only")
        assert git("rev-list","--count",base+"..HEAD") == "1"
        assert result["outstanding"]
