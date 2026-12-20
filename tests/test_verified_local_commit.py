import pytest

from birds.canvas import work_evidence as evidence


def state():
    receipt = {"head": "r1", "command": "git diff --stat", "ok": True, "complete": True, "exit": 0}
    suite = {"status": "ok", "head": "r1", "confirmed_summary": True}
    return ({"made": ["r1"], "head": "r1", "last_run": receipt, "check_evidence": {"pytest": suite}},
            {"files": {"app.py": "write", "tests/check.py": "write"}})


@pytest.mark.parametrize("command", ["git commit -m repair -- app.py",
                                     "git commit -m 'Fix: check' -- app.py tests/check.py"])
def test_only_literal_paths_under_current_test(command):
    project, mem = state()
    call = {"command": command}
    assert evidence.local_delivery(project, mem, "r1", call)
    for field in ("steer_seen", "steer_pending", "delivered_at_limit"):
        assert not evidence.local_delivery(project, {**mem, field: True}, "r1", call)
    assert not evidence.local_delivery(project, mem, "r0", call)
    assert not evidence.local_delivery(project, mem, "r1", {**call, "directory": "src"})
    assert not evidence.local_delivery(project, mem, "r1", {**call, "background": True})
    for key in ("timed_out", "unverified", "background", "changed_during_run"):
        receipt = {**project["last_run"], key: True}
        assert not evidence.local_delivery({**project, "last_run": receipt}, mem, "r1", call)
    project["check_evidence"]["pytest"]["status"] = "fail"
    assert not evidence.local_delivery(project, mem, "r1", call)


@pytest.mark.parametrize("command", [
    "git push", "git commit -am msg", "git commit -m ok -- other", "git commit -m ok -- .",
    "git commit -m ok -- ../app.py", "git commit -m ok -- app.py && echo x", "git commit -m ok -- *.py",
    "git commit -m ok -- app.py app.py", "git commit -m ok -- -a", "git commit -m ok -- :/app.py",
    "git commit -m ok -- app.py\ngit status", "git commit -m ok -- app.py tests/unknown.py",
    "git commit --amend -m msg -- app.py", "git commit -m '  ' -- app.py", "git status",
    'git commit -m "$(pwd)" -- app.py',
])
def test_no_broadening(command):
    project, mem = state()
    assert not evidence.local_delivery(project, mem, "r1", {"command": command})
