"""Git delivery in disposable workers, without writing credentials or identity settings."""
import json
import os
import subprocess
import sys

import pytest

from birds import standalone as cli


@pytest.mark.parametrize("configured", ["none", "local", "env", "explicit", "disabled", "partial", "restricted"])
def test_worker_identity(tmp_path, configured):
    env = {"HOME": str(tmp_path), "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CEILING_DIRECTORIES": str(tmp_path.parent)}
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, env=env, text=True, timeout=10).strip()
    git("init", "-b", "main")
    git("-c", "user.name=Seed", "-c", "user.email=seed@example.invalid", "commit", "--allow-empty", "-m", "seed")
    base = git("rev-parse", "HEAD")
    if configured in ("local", "partial"):
        git("config", "user.name", "Custom")
    if configured == "local":
        git("config", "user.email", "custom@example.invalid")
    if configured == "restricted":
        git("config", "user.useConfigOnly", "true")
    if configured == "env":
        env.update(GIT_AUTHOR_NAME="Custom", GIT_AUTHOR_EMAIL="custom@example.invalid",
                   GIT_COMMITTER_NAME="Custom", GIT_COMMITTER_EMAIL="custom@example.invalid")
    old = git("config", "--list")
    def run(cmd):
        a = {"command": cmd, "_isolated_git": configured != "disabled", "_isolated_base": base}
        out = subprocess.check_output([sys.executable, "-IB", "-c", cli.WORKER],
                                      input=json.dumps(["project_run", a]), cwd=tmp_path, env=env,
                                      text=True, timeout=15)
        return json.loads(out)
    assert git("config", "--list") == old
    if configured in ("disabled", "partial", "restricted"):
        assert run('test -z "$GIT_CONFIG_COUNT"')["exit"] == 0
        outcome = run("git commit --allow-empty -m example")
        if configured == "restricted":
            assert outcome["exit"] != 0
        assert "bird-agent@example.invalid" not in git("log", "-1", "--format=%ae %ce")
    else:
        prefix = "git -c user.name=Custom -c user.email=custom@example.invalid" if configured=="explicit" else "git"
        assert run(prefix + " commit --allow-empty -m example")["exit"] == 0
        expected = "bird-agent@example.invalid" if configured == "none" else "custom@example.invalid"
        assert git("log", "-1", "--format=%ae %ce") == f"{expected} {expected}"
    assert git("config", "--list") == old
    assert not (tmp_path / ".gitconfig").exists()


@pytest.mark.parametrize("request_text,dirty,external,enabled", [
    ("Review this file.", False, True, False), ("Do not commit.", False, True, False),
    ("Fix and commit your changes.", True, True, False),
    ("Fix and commit your changes.", False, False, False),
    ("Fix and commit your changes.", False, True, True),
    ("Fix it, commit the patch when I say so.", False, True, False),
    ("Change nothing. Please commit to reviewing this tomorrow.", False, True, False),
    ("Corrige ce bug et fais un commit après ma validation.", False, True, False),
    ("Fix this. Commit the changes, but wait for my permission.", False, True, False),
])
def test_control_is_host_only(monkeypatch,request_text,dirty,external,enabled):
    for key in list(os.environ):
        if key == "EMAIL" or key.startswith(("GIT_CONFIG", "GIT_AUTHOR_", "GIT_COMMITTER_")):
            monkeypatch.delenv(key)
    seen = []
    def run(*pos, **kw):
        name, args = json.loads(kw["input"])
        reply = {"head":"rev"}
        if name == "git_receipt":
            reply.update(status="dirty" if dirty else "clean", oid="1"*40, changed=False, branch="main")
        if name == "project_run":
            seen.append(args["_isolated_git"])
            reply.update(exit=0, timed_out=False, output="ok")
        return subprocess.CompletedProcess(pos,0,json.dumps(reply))
    monkeypatch.setattr(cli.subprocess, "run", run)
    def send(payload,timeout):
        if seen:
            return {"choices":[{"message":{"content":"Checked."},"finish_reason":"stop"}]}
        call = {"function":{"name":"project_run","arguments":{"command":"git status"}}}
        return {"choices":[{"message":{"tool_calls":[call]},"finish_reason":"tool_calls"}]}
    cli.session(request_text,model="fixture",prefix=[],transport=send,effort="high",external_limits=external,max_steps=8)
    assert seen == [enabled]


def test_real_commit_is_root_only_and_does_not_override_nested_policy(tmp_path):
    env = {"HOME": str(tmp_path), "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CEILING_DIRECTORIES": str(tmp_path.parent)}

    def git(repo, *args):
        return subprocess.check_output(["git", *args], cwd=repo, env=env, text=True, timeout=10).strip()

    nested = tmp_path / "sub"
    nested.mkdir()
    for repo in (tmp_path, nested):
        git(repo, "init", "-b", "main")
        git(repo, "-c", "user.name=Seed", "-c", "user.email=seed@example.invalid",
            "commit", "--allow-empty", "-m", repo.name)
    base = git(tmp_path, "rev-parse", "HEAD")

    def run(command, directory="", baseline=base):
        args = {"command": command, "directory": directory, "_isolated_git": True, "_isolated_base": baseline}
        result = subprocess.check_output([sys.executable, "-IB", "-c", cli.WORKER],
                                         input=json.dumps(["project_run", args]), cwd=tmp_path,
                                         env=env, text=True, timeout=15)
        return json.loads(result)["exit"]

    git(nested, "config", "user.useConfigOnly", "true")
    assert run("git -C sub commit --allow-empty -m nested") != 0
    assert run("cd sub && git commit --allow-empty -m nested") != 0
    assert run("git commit --allow-empty -m nested", "sub") != 0
    git(nested, "config", "user.name", "Local")
    git(nested, "config", "user.email", "local@example.invalid")
    assert run("git -C sub commit --allow-empty -m nested") == 0
    assert git(nested, "log", "-1", "--format=%ae %ce") == "local@example.invalid local@example.invalid"
    assert run('test -z "$GIT_CONFIG_COUNT"') == 0
    run("git commit --allow-empty -m unrelated", baseline=git(nested, "rev-parse", "HEAD"))
    assert "bird-agent@example.invalid" not in git(tmp_path, "log", "-1", "--format=%ae %ce")
    (tmp_path / "sample.txt").write_text("ok")
    assert run("git add -- sample.txt") == 0
    assert run("git commit -m 'Save the sample' -- sample.txt") == 0
    assert git(tmp_path, "log", "-1", "--format=%an %ae") == "Bird Agent bird-agent@example.invalid"
    assert run("git config user.name New && git config user.email new@example.invalid"
               " && git commit --allow-empty -m configured") == 0
    assert git(tmp_path, "log", "-1", "--format=%ae %ce") == "new@example.invalid new@example.invalid"


@pytest.mark.parametrize("command", [
    "git status", "pytest", "git add -- foo && git commit -m example", "git commit -m one; git status",
    "git commit -m one\ngit status", "git commit -m one | cat", "git commit -m one >log",
    'git commit -m "$(printf example)"', 'git commit -m "`printf example`"', 'git commit -m "$MESSAGE"',
    "git -C sub commit -m example", "git commit -m example -- ../x", "git commit -m example -- /abs",
    "git commit -m example -- '*.py'", "git commit --amend -m example", "git commit -m ' '",
    "git commit -m example -- file && true", "git commit -m example -- :/other",
])
def test_nonliteral_calls_are_never_given_an_identity(command, monkeypatch):
    worker = {}
    exec(cli.WORKER.split("def main(name,a):")[0], worker)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: pytest.fail("unexpected config probe"))
    assert not worker["_anonymous_commit"](
        {"command": command, "_isolated_git": True, "_isolated_base": "1" * 40}, {})


def test_model_cannot_supply_control(monkeypatch):
    def run(*pos, **kw):
        name, args = json.loads(kw["input"])
        if name == "project_run":
            assert args["_isolated_git"] is False
            assert not args["_isolated_base"]
        return subprocess.CompletedProcess(pos, 0, json.dumps({"head": "rev"}))
    monkeypatch.setattr(cli.subprocess, "run", run)
    cli.Project([], []).rpc("project_run", {"command": "git commit -m example",
                                           "_isolated_git": True, "_isolated_base": "1" * 40})


@pytest.mark.parametrize("prefix,override,enabled", [
    (["docker", "exec", "-i", "test-worker"], False, True),
    (["custom"], False, False),
    (["docker", "exec", "-i", "--help"], False, False),
    ([], True, False),
])
def test_isolation_and_host_override(monkeypatch, prefix, override, enabled):
    seen = []
    if override:
        monkeypatch.setenv("GIT_AUTHOR_EMAIL", "keep-private@example.invalid")

    def run(*pos, **kw):
        assert "keep-private@example.invalid" not in repr(kw)
        name, args = json.loads(kw["input"])
        reply = {"head": "rev"}
        if name == "git_receipt":
            reply.update(status="clean", oid="2" * 40, changed=False, branch="main")
        if name == "project_run":
            seen.append((args["_isolated_git"], args["_isolated_base"]))
            reply.update(exit=0, timed_out=False, output="ok")
        return subprocess.CompletedProcess(pos, 0, json.dumps(reply))

    monkeypatch.setattr(cli.subprocess, "run", run)

    def send(payload, timeout):
        if seen:
            return {"choices": [{"message": {"content": "Checked."}, "finish_reason": "stop"}]}
        call = {"function": {"name": "project_run", "arguments": {"command": "git commit -m example"}}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}
    cli.session("Fix it and commit your changes.", model="fixture", prefix=prefix, transport=send,
                effort="high", external_limits=not prefix, max_steps=8)
    assert seen == [(enabled, "2" * 40 if enabled else "")]


@pytest.mark.parametrize("request_text,requested", [
    ("Do not use the network. Fix the test and commit your changes locally. Do not push.", True),
    ("Fix it and commit your changes locally.", True),
    ("Ne modifie pas les tests. Corrige le code puis crée un commit.", True),
    ("Fix it and do not commit your changes locally.", False),
    ("Never commit. Fix it and commit your changes.", False),
    ("Fix it and commit the patch when I say so.", False),
    ("Please commit to reviewing this tomorrow.", False),
    ("Corrige ce bug et fais un commit après ma validation.", False),
    ("Fix it. Commit the changes, but wait for my permission.", False),
])
def test_local_delivery_is_distinct_from_pushing(request_text, requested):
    assert cli.commit_requested(request_text) is requested
